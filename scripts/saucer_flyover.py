"""Saucer fly-over (section 4m): a green-screen cargo saucer comes out of the distance on the main screen (A),
grows in true perspective as it flies at the room just above eye level, leaves through A's top edge, then streaks
along the ceiling upstage -> downstage seen from underneath.

usage:
  saucer_flyover.py SIDE.mp4 UNDER.mp4 OUT SCREEN [W H] [key=value ...]
    SCREEN = A | CEILMAP (master, packed into the 2160 x 3840 map v2) | CEIL (physical strip, landscape,
             x = upstage -> downstage, y = across FHL..FHR) | preview (A over the A star flow on top, the
             ceiling strip over the ceiling star flow below; needs bga=, bgc=)
  timing:  ta=12 (s until the saucer has left A's top edge)  keep=4  tau=0.35  tc=2.6 (ceiling crossing)
           lead=0.25 (ceiling entry starts this long before ta)  tail=0.6 (empty end)  fade=1.5
  A path:  w1=0.75 (saucer width at exit, fraction of W)  yh=0.42 (horizon / vanishing height, fraction of H)
           xh=0.56  drift=-0.06 (sideways drift per unit of on-screen width; negative = toward the left)
  ceiling: dc=1.25 (saucer diameter / ceiling width)  across=0.5  blur=3 (motion-blur sub-frames on the ceiling)
  speed=1  whole flight faster (1.3 = 30% faster): divides ta, keep, tau, tc, lead and fade (hover motion unchanged)
  slow=1   play the clips slower (optical-flow in-betweens); the side clip ping-pongs so the approach can be any length
  matte / prores [premult] / fps= / lo= hi= / test=t1,t2
Output on black (premultiplied fill); `matte` also writes the _MATTE file for MAKE_PRORES_ALPHA.bat.
"""
import sys, os, subprocess, tempfile, numpy as np, cv2
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from enc10 import hevc10, dither10, to16
from ceiling_map import pack

PEAK = 0.90
SRC_FPS = 24
args = sys.argv[1:]
SIDE, UNDER, OUT, SCREEN = args[:4]
rest = args[4:]
if SCREEN in ("A", "CEIL") and len(rest) >= 2 and "=" not in rest[0]:
    W, H = int(rest[0]), int(rest[1]); rest = rest[2:]
else:
    W, H = {"A": (3840, 1536), "CEIL": (4800, 960), "CEILMAP": (4800, 960), "preview": (1280, 512)}[SCREEN]
kv = dict(a.split("=", 1) for a in rest if "=" in a)
flags = {a for a in rest if "=" not in a}
g = lambda k, d: float(kv.get(k, d))
TA, KEEP, TAU, TC, LEAD, TAIL, FADE = g("ta", 12), g("keep", 4), g("tau", 0.35), g("tc", 2.6), g("lead", 0.25), g("tail", 0.6), g("fade", 1.5)
W1, YH, XH, DRIFT = g("w1", 0.75), g("yh", 0.42), g("xh", 0.56), g("drift", -0.06)
DC, ACROSS, BLUR, SLOW = g("dc", 1.25), g("across", 0.5), int(g("blur", 3)), g("slow", 1)
SPEED = g("speed", 1.0)                 # whole flight faster (>1) or slower: every flight time divided by it
TA, KEEP, TAU, TC, LEAD, FADE = TA / SPEED, KEEP / SPEED, TAU / SPEED, TC / SPEED, LEAD / SPEED, FADE / SPEED
K_LO, K_HI = g("klo", 0.15), g("khi", 0.45)          # backdrop green difference measures about 0.85
PREVIEW = SCREEN == "preview"
FPS = int(kv.get("fps", 30 if PREVIEW else 60))
DUR = TA + TC - LEAD + TAIL
NF = int(round(DUR * FPS))


def key(f):
    r, gg, b = f[..., 0], f[..., 1], f[..., 2]
    k = gg - np.maximum(r, b)
    s = np.clip((k - K_LO) / (K_HI - K_LO), 0, 1); a = 1 - s * s * (3 - 2 * s)
    f = f.copy(); f[..., 1] = np.minimum(gg, np.maximum(r, b))
    knee = 0.75; over = np.maximum(f - knee, 0)
    f = np.where(f > knee, knee + (PEAK - knee) * (1 - np.exp(-over / (PEAK - knee))), f)
    a = cv2.GaussianBlur(a, (0, 0), 0.6)
    return np.concatenate([f * a[..., None], a[..., None]], 2)


class Clip:
    """keyed, cropped, cached clip with optical-flow in-betweens"""
    def __init__(self, path):
        sw, sh = 1920, 1080
        cdir = os.path.join(tempfile.gettempdir(), f"saucer_{os.path.basename(path)}_{os.path.getsize(path)}_{K_LO}_{K_HI}")
        os.makedirs(cdir, exist_ok=True); meta = os.path.join(cdir, "meta.npy")
        if not os.path.exists(meta):
            dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-an", "-vf", f"scale={sw}:{sh}", "-f", "rawvideo",
                                    "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
            raw = os.path.join(cdir, "raw.u8"); n = 0
            with open(raw, "wb") as fo:
                while True:
                    b = dec.stdout.read(sw * sh * 3)
                    if len(b) < sw * sh * 3: break
                    fo.write(b); n += 1
            dec.wait()
            R8 = np.memmap(raw, np.uint8, "r").reshape(n, sh, sw, 3)
            U = np.zeros((sh, sw), np.float32)
            for i in range(n): U = np.maximum(U, key(R8[i].astype(np.float32) / 255)[..., 3])
            nl, lab, st, _ = cv2.connectedComponentsWithStats((U > 0.01).astype(np.uint8))
            big = st[1:, 4].max()
            keep = np.isin(lab, [l for l in range(1, nl) if st[l, 4] > 0.005 * big]).astype(np.uint8)
            keep = cv2.dilate(keep, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
            yy, xx = np.where(keep); p = 8
            y0, y1, x0, x1 = max(0, yy.min() - p), min(sh, yy.max() + p + 1), max(0, xx.min() - p), min(sw, xx.max() + p + 1)
            KM = cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 2)[y0:y1, x0:x1, None]
            C = np.lib.format.open_memmap(os.path.join(cdir, "crop.npy"), "w+", np.float16, (int(n), int(y1 - y0), int(x1 - x0), 4))
            for i in range(n): C[i] = key(R8[i, y0:y1, x0:x1].astype(np.float32) / 255) * KM
            C.flush(); del C, R8; os.remove(raw)
            np.save(meta, np.array([n, y0, y1, x0, x1], np.int64))
        self.n = int(np.load(meta)[0])
        self.C = np.load(os.path.join(cdir, "crop.npy"), mmap_mode="r")
        self.h, self.w = self.C.shape[1:3]
        ext = []
        for i in range(0, self.n, 4):
            ys, xs = np.where(self.C[i, ::2, ::2, 3] > 0.02)
            ext.append((xs.min() * 2, xs.max() * 2, ys.min() * 2, ys.max() * 2))
        ext = np.array(ext, np.float32)
        self.x0, self.x1, self.y0, self.y1 = ext[:, 0].min(), ext[:, 1].max(), ext[:, 2].min(), ext[:, 3].max()
        self.piv = np.array([(self.x0 + self.x1) / 2, (self.y0 + self.y1) / 2], np.float32)
        self.width = float(np.median(ext[:, 1] - ext[:, 0]))
        self.yy, self.xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        self.dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); self.fc = {}

    def grey(self, i):
        c = self.C[i].astype(np.float32)
        gimg = cv2.resize(c[..., :3].mean(2) + 0.25 * c[..., 3], (self.w // 2, self.h // 2), interpolation=cv2.INTER_AREA)
        return np.clip(gimg * 255, 0, 255).astype(np.uint8)

    def at(self, f):                        # f = source frame (float, clamped)
        f = min(max(f, 0), self.n - 1); i = min(int(f), self.n - 2); a = f - i
        if a < 1e-3: return self.C[i].astype(np.float32)
        if a > 1 - 1e-3: return self.C[i + 1].astype(np.float32)
        if i not in self.fc:
            self.fc.clear()
            A, B = self.grey(i), self.grey(i + 1)
            fw, bw = self.dis.calc(A, B, None), self.dis.calc(B, A, None)
            self.fc[i] = (cv2.resize(fw, (self.w, self.h)) * 2, cv2.resize(bw, (self.w, self.h)) * 2)
        fw, bw = self.fc[i]
        P = cv2.remap(self.C[i].astype(np.float32), self.xx - a * fw[..., 0], self.yy - a * fw[..., 1], cv2.INTER_LINEAR)
        Q = cv2.remap(self.C[i + 1].astype(np.float32), self.xx - (1 - a) * bw[..., 0], self.yy - (1 - a) * bw[..., 1], cv2.INTER_LINEAR)
        return (1 - a) * P + a * Q

    def place(self, img, scale, cx, cy, ang, OW, OH):
        k = min(1.0, scale * 1.6)           # area-prefilter big downscales
        if k < 0.999:
            img = cv2.resize(img, (max(2, int(self.w * k)), max(2, int(self.h * k))), interpolation=cv2.INTER_AREA)
        M = cv2.getRotationMatrix2D((float(self.piv[0] * k), float(self.piv[1] * k)), float(ang), scale / k)
        M[:, 2] += np.array([cx, cy]) - self.piv * k
        return cv2.warpAffine(img, M, (OW, OH), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)


side, under = Clip(SIDE), Clip(UNDER)
ASP_DN = (side.y1 - side.piv[1]) / side.width          # extent below the pivot, per unit width

# ---- main screen (A) path: perspective with a constant-zoom start (as the nebula ring)
def a_width(t, AW):
    w1 = W1 * AW
    if t >= TA - KEEP: return w1 * TAU / (TA + TAU - t)
    wk = w1 * TAU / (KEEP + TAU)
    return wk * np.exp(-(TA - KEEP - t) / (KEEP + TAU))
def a_state(t, AW, AH):
    w = a_width(t, AW); yh = YH * AH
    kup = yh / (W1 * AW) + ASP_DN                          # height above eye level, per unit width: bottom edge hits row 0 at ta
    return w, XH * AW + DRIFT * w, yh - kup * w
def pingpong(f, n):
    p = 2 * (n - 1); f = f % p
    return f if f <= n - 1 else p - f

def render_A(t, AW, AH):
    if t >= TA: return np.zeros((AH, AW, 4), np.float32)
    w, cx, cy = a_state(t, AW, AH)
    img = side.at(pingpong(t / SLOW * SRC_FPS, side.n))
    out = side.place(img, w / side.width, cx, cy, 1.5 * np.sin(t * 0.7), AW, AH)
    fa = min(1.0, t / FADE); fa = fa * fa * (3 - 2 * fa)
    return out * fa

# ---- ceiling: landscape physical strip, x = upstage -> downstage, y = across
def render_C(t, CWp, CHp):
    t0 = TA - LEAD
    out = np.zeros((CHp, CWp, 4), np.float32)
    if t < t0 - 0.1 or t > t0 + TC + 0.1: return out
    d = DC * CHp; sc = d / under.width
    nose = (under.x1 - under.piv[0]) * sc; tailx = (under.piv[0] - under.x0) * sc
    img = under.at(min((t - t0) / SLOW * SRC_FPS, under.n - 1))
    v = (CWp + nose + tailx) / TC
    subs = max(1, BLUR)
    for s in range(subs):                                 # sub-frame motion blur across one frame interval
        ts = t + (s / subs - 0.5 + 0.5 / subs) / FPS
        cx = -nose + v * (ts - t0)
        out += under.place(img, sc, cx, ACROSS * CHp, 2 * np.sin(ts * 1.3), CWp, CHp)
    return out / subs

def frame(j):
    t = j / FPS
    if SCREEN == "A": return render_A(t, W, H)
    if SCREEN == "CEIL": return render_C(t, W, H)
    if SCREEN == "CEILMAP":
        c = render_C(t, 4800, 960)                        # landscape physical -> physical (top = upstage) -> map v2
        return pack(np.ascontiguousarray(c.transpose(1, 0, 2)))

OW, OH = {"A": (W, H), "CEIL": (W, H), "CEILMAP": (2160, 3840)}.get(SCREEN, (1280, 772))
print(f"{SCREEN}: {DUR:.2f} s = {NF} frames at {FPS} fps; side clip width {side.width:.0f} px, under {under.width:.0f} px; "
      f"A exit width {W1 * 3840:.0f} px at 4K; ceiling crossing {TC} s from {TA - LEAD:.2f} s", flush=True)
for tt in [x * TA / 12 for x in (0, 4, 8, 10, 11, 11.5, 11.8)]:
    w, cx, cy = a_state(tt, 3840, 1536); print(f"  A t={tt:5.1f}: width {w:6.0f}px centre ({cx:5.0f},{cy:5.0f}) at 4K", flush=True)

lo, hi = int(kv.get("lo", 0)), int(kv.get("hi", NF))
if "test" in kv:
    for tt in [float(v) for v in kv["test"].split(",")]:
        j = int(round(tt * FPS))
        a = render_A(j / FPS, 1280, 512); c = render_C(j / FPS, 1280, 256)
        red = np.array([0.6, 0, 0], np.float32)
        im = np.vstack([a[..., :3] + red * (1 - a[..., 3:]), np.full((4, 1280, 3), 1, np.float32), c[..., :3] + red * (1 - c[..., 3:])])
        cv2.imwrite(OUT.rsplit(".", 1)[0] + f"_t{tt:05.2f}.png", (np.clip(im, 0, 1)[..., ::-1] * 255 + .5).astype(np.uint8))
elif PREVIEW:
    def bgdec(p, w, h):
        return subprocess.Popen(["ffmpeg", "-v", "error", "-stream_loop", "-1", "-i", p, "-vf", f"scale={w}:{h},fps={FPS}",
                                 "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    ba, bc = bgdec(kv["bga"], 1280, 512), bgdec(kv["bgc"], 1280, 256)
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1280x772", "-r", str(FPS),
                            "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-pix_fmt", "yuv420p",
                            "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
    for j in range(NF):
        t = j / FPS
        A = np.frombuffer(ba.stdout.read(1280 * 512 * 3), np.uint8).reshape(512, 1280, 3).astype(np.float32) / 255
        Cb = np.frombuffer(bc.stdout.read(1280 * 256 * 3), np.uint8).reshape(256, 1280, 3).astype(np.float32) / 255
        fa, fc = render_A(t, 1280, 512), render_C(t, 1280, 256)
        top = A * (1 - fa[..., 3:]) + fa[..., :3]; bot = Cb * (1 - fc[..., 3:]) + fc[..., :3]
        im = np.vstack([top, np.full((4, 1280, 3), 0.35, np.float32), bot])
        enc.stdin.write((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8).tobytes())
    enc.stdin.close(); enc.wait(); ba.kill(); bc.kill()
elif "prores" in flags:
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba64le", "-s", f"{OW}x{OH}",
                            "-r", str(FPS), "-i", "-", "-c:v", "prores_ks", "-profile:v", "4", "-vendor", "apl0",
                            "-alpha_bits", "16", "-pix_fmt", "yuva444p10le",
                            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", OUT], stdin=subprocess.PIPE)
    for j in range(lo, hi):
        f = frame(j); rgb, a = f[..., :3], f[..., 3:]
        if "premult" not in flags: rgb = np.where(a > 1e-3, rgb / np.maximum(a, 1e-3), 0)
        enc.stdin.write(to16(np.concatenate([rgb, a], 2)).tobytes())
    enc.stdin.close(); enc.wait()
else:
    dith = dither10(OH, OW)
    enc = hevc10(OW, OH, FPS, OUT)
    menc = hevc10(OW, OH, FPS, OUT.rsplit(".", 1)[0] + "_MATTE." + OUT.rsplit(".", 1)[1]) if "matte" in flags else None
    for j in range(lo, hi):
        f = frame(j); rgb, a = np.clip(f[..., :3], 0, 1), np.clip(f[..., 3:], 0, 1)
        enc.stdin.write(to16(rgb + dith * (rgb > 0)).tobytes())
        if menc: menc.stdin.write(to16(np.repeat(a, 3, 2)).tobytes())
    enc.stdin.close(); enc.wait()
    if menc: menc.stdin.close(); menc.wait()
