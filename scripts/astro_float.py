"""Floating astronaut overlay (section 4k): green-screen clips of an astronaut drifting in place, all starting
and ending on the same pose, chained one after another and floated slowly right -> left across a screen
(house left by default), entering fully off the right edge and leaving fully off the left.

usage:
  astro_float.py OUT W H clips=A.mp4,B.mp4,C.mp4 [order=1,2,3,1,2] [height=0.35] [y=0.52 | yin= yout=] [bob=0.05]
                 [roll=4] [tail=1.5] [tailspeed=2] [head=0.75] [headspeed=2] [bridge=0.2] [preview=BG.mp4] [test=t1,..] [fps=60] [matte] [prores [premult]]
                 [lo= hi=] [ltr]

  clips      the source clips (same pose at start and end, so any order joins); order = which clip plays when
  tail       the last `tail` seconds of each clip are played `tailspeed` x faster (the clips ease to a stop
             there); head/headspeed do the same for the slow first moments; speed changes ease over 0.5 s;
  bridge     seconds of optical-flow morph from each clip's last frame into the next clip's first
  height     the astronaut's height (median over the clips, as keyed) as a fraction of H
  y          centre height, fraction of H (yin/yout: drift from one to the other across the pass); bob = slow up/down drift, fraction of H; roll = gentle rock, +/- deg
  The crossing lasts exactly as long as the chained clips; ltr = left -> right instead.
  preview    composite (over, uses the matte) on a looped background clip -> H.264 30 fps CRF 24
Masters as helmet_float.py: H.265 10-bit fill premultiplied on black (+ `matte` = _MATTE file), or `prores`.
Joins between clips are bridged by the same optical-flow in-betweens as every other frame.
"""
import sys, os, subprocess, tempfile, numpy as np, cv2
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from enc10 import hevc10, dither10, to16

K_LO, K_HI = 0.06, 0.17     # green-difference key (backdrop measures about 0.27)
PEAK = 0.90
SRC_FPS = 24

args = sys.argv[1:]
OUT, W, H = args[0], int(args[1]), int(args[2])
kv = dict(a.split("=", 1) for a in args[3:] if "=" in a)
flags = {a for a in args[3:] if "=" not in a}
CLIPS = kv["clips"].split(",")
ORDER = [int(v) - 1 for v in kv.get("order", "1,2,3,1,2").split(",")]
HEIGHT = float(kv.get("height", 0.35))
YC = float(kv.get("y", 0.52))
Y_IN = float(kv.get("yin", YC))    # centre height at entry / exit (fraction of H); y = both
Y_OUT = float(kv.get("yout", YC))
BOB = float(kv.get("bob", 0.05))
ROLL = float(kv.get("roll", 4))
TAIL = float(kv.get("tail", 1.5))
TAILSPEED = float(kv.get("tailspeed", 2))
HEAD = float(kv.get("head", 0.75))
HEADSPEED = float(kv.get("headspeed", 2))
BRIDGE = float(kv.get("bridge", 0.2))   # seconds of flow morph from one clip's last frame to the next one's first
PREVIEW = kv.get("preview")
TEST = [float(v) for v in kv["test"].split(",")] if "test" in kv else None
FPS = int(kv.get("fps", 30 if PREVIEW else 60))
LTR = "ltr" in flags


def key(f):
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    k = g - np.maximum(r, b)
    s = np.clip((k - K_LO) / (K_HI - K_LO), 0, 1); a = 1 - s * s * (3 - 2 * s)
    f = f.copy(); f[..., 1] = np.minimum(g, np.maximum(r, b))
    knee = 0.75; over = np.maximum(f - knee, 0)
    f = np.where(f > knee, knee + (PEAK - knee) * (1 - np.exp(-over / (PEAK - knee))), f)
    a = cv2.GaussianBlur(a, (0, 0), 0.6)
    return np.concatenate([f * a[..., None], a[..., None]], 2)


# ---- key every clip once into one shared crop (union of all clips), float16 memmap cache
tag = "astro_" + "_".join(f"{os.path.basename(c)}{os.path.getsize(c)}" for c in CLIPS) + f"_{K_LO}_{K_HI}"
cdir = os.path.join(tempfile.gettempdir(), tag[:200]); os.makedirs(cdir, exist_ok=True)
meta = os.path.join(cdir, "meta.npy")
probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0", CLIPS[0]], capture_output=True, text=True).stdout.strip().split(",")
sw, sh = int(probe[0]), int(probe[1])
if not os.path.exists(meta):
    raws, U = [], np.zeros((sh, sw), np.float32)
    for ci, c in enumerate(CLIPS):
        dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", c, "-an", "-vf", f"scale={sw}:{sh}", "-f", "rawvideo",
                                "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        raw = os.path.join(cdir, f"raw{ci}.u8"); n = 0
        with open(raw, "wb") as fo:
            while True:
                b = dec.stdout.read(sw * sh * 3)
                if len(b) < sw * sh * 3: break
                fo.write(b); n += 1
        dec.wait()
        R8 = np.memmap(raw, np.uint8, "r").reshape(n, sh, sw, 3)
        for i in range(n):
            U = np.maximum(U, key(R8[i].astype(np.float32) / 255)[..., 3])
        raws.append((raw, n)); del R8
    nl, lab, st, _ = cv2.connectedComponentsWithStats((U > 0.01).astype(np.uint8))
    big = st[1:, 4].max()
    keep = np.isin(lab, [l for l in range(1, nl) if st[l, 4] > 0.005 * big]).astype(np.uint8)
    keep = cv2.dilate(keep, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    yy, xx = np.where(keep)
    p = 8; y0, y1, x0, x1 = max(0, yy.min() - p), min(sh, yy.max() + p + 1), max(0, xx.min() - p), min(sw, xx.max() + p + 1)
    if y0 == 0 or x0 == 0 or y1 == sh or x1 == sw:
        print("WARNING: keyed object touches the source frame edge", (y0, y1, x0, x1), flush=True)
    KM = cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 2)[y0:y1, x0:x1, None]
    ns = [n for _, n in raws]
    C = np.lib.format.open_memmap(os.path.join(cdir, "crop.npy"), "w+", np.float16,
                                  (int(sum(ns)), int(y1 - y0), int(x1 - x0), 4))
    o = 0
    for raw, n in raws:
        R8 = np.memmap(raw, np.uint8, "r").reshape(n, sh, sw, 3)
        for i in range(n):
            C[o + i] = key(R8[i, y0:y1, x0:x1].astype(np.float32) / 255) * KM
        o += n; del R8; os.remove(raw)
    C.flush(); del C
    np.save(meta, np.array(ns + [y0, y1, x0, x1], np.int64))
m = [int(v) for v in np.load(meta)]
NS, (cy0, cy1, cx0, cx1) = m[:len(CLIPS)], m[len(CLIPS):]
OFF = np.concatenate([[0], np.cumsum(NS)])[:-1]
C = np.load(os.path.join(cdir, "crop.npy"), mmap_mode="r")
ch, cw = C.shape[1:3]
yy, xx = np.mgrid[0:ch, 0:cw].astype(np.float32)

# ---- the played sequence: clip frames in ORDER; per-clip time warp (tail sped up)
def warp_table(n):
    """output seconds -> source frame index (float) for one clip of n frames"""
    T = (n - 1) / SRC_FPS
    s = np.linspace(0, T, 4000)
    a, b = T - TAIL - 0.25, T - TAIL + 0.25
    z = np.clip((s - a) / (b - a), 0, 1); v = 1 + (TAILSPEED - 1) * z * z * (3 - 2 * z)
    a, b = HEAD - 0.25, HEAD + 0.25                       # the clips also ease in: speed up the start
    z = np.clip((s - a) / (b - a), 0, 1); v = np.maximum(v, HEADSPEED + (1 - HEADSPEED) * z * z * (3 - 2 * z))
    u = np.concatenate([[0], np.cumsum((1 / v[1:] + 1 / v[:-1]) / 2 * np.diff(s))])
    return u, s * SRC_FPS
SEG = []                                   # (start time, length, clip index, u table, frame table)
t0 = 0.0
for ci in ORDER:
    u, fr = warp_table(NS[ci]); L = float(u[-1]) + BRIDGE            # then morph to the next clip's first frame
    SEG.append((t0, L, ci, u, fr)); t0 += L
DUR = t0
NF = int(round(DUR * FPS))

def src_pos(t):
    """-> (frame A, frame B, blend) in the crop cache; B may be the next clip's first frame"""
    for k, (s0, L, ci, u, fr) in enumerate(SEG):
        if t < s0 + L or k == len(SEG) - 1: break
    lt = min(max(t - s0, 0), L)
    n = NS[ci]
    if lt >= u[-1]:                                   # bridge: last frame -> next clip's first frame
        a = (lt - u[-1]) / (L - u[-1])
        nxt = SEG[k + 1][2] if k + 1 < len(SEG) else ci
        return OFF[ci] + n - 1, OFF[nxt], float(min(a, 1))
    f = float(np.interp(lt, u, fr)); i = min(int(f), n - 2)
    return OFF[ci] + i, OFF[ci] + i + 1, f - i

# ---- optical-flow in-betweens
dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
fs = 0.5; gw, gh = int(cw * fs), int(ch * fs)
def grey(i):
    c = C[i].astype(np.float32)
    g = cv2.resize(c[..., :3].mean(2) + 0.25 * c[..., 3], (gw, gh), interpolation=cv2.INTER_AREA)
    return np.clip(g * 255, 0, 255).astype(np.uint8)
fcache = {}
def flows(i, j):
    if (i, j) not in fcache:
        fcache.clear()
        a, b = grey(i), grey(j)
        fw, bw = dis.calc(a, b, None), dis.calc(b, a, None)
        fcache[(i, j)] = (cv2.resize(fw, (cw, ch)) / fs, cv2.resize(bw, (cw, ch)) / fs)
    return fcache[(i, j)]
def at(t):
    i, j, a = src_pos(t)
    if a < 1e-4: return C[i].astype(np.float32)
    if a > 1 - 1e-4: return C[j].astype(np.float32)
    fw, bw = flows(i, j)
    A = cv2.remap(C[i].astype(np.float32), xx - a * fw[..., 0], yy - a * fw[..., 1], cv2.INTER_LINEAR,
                  borderMode=cv2.BORDER_CONSTANT)
    B = cv2.remap(C[j].astype(np.float32), xx - (1 - a) * bw[..., 0], yy - (1 - a) * bw[..., 1], cv2.INTER_LINEAR,
                  borderMode=cv2.BORDER_CONSTANT)
    return (1 - a) * A + a * B

# ---- size and path
hs, ext = [], []
for i in range(0, len(C), 4):
    a = C[i, ::2, ::2, 3] > 0.01
    ys, xs = np.where(a)
    hs.append((ys.max() - ys.min()) * 2); ext.append((xs.min() * 2, xs.max() * 2, ys.min() * 2, ys.max() * 2))
ext = np.array(ext); hs = np.array(hs)
SCALE = HEIGHT * H / float(np.median(hs))
PIV = np.array([(ext[:, 0].min() + ext[:, 1].max()) / 2, (ext[:, 2].min() + ext[:, 3].max()) / 2], np.float32)
R = SCALE * float(np.hypot(np.maximum(PIV[0] - ext[:, 0], ext[:, 1] - PIV[0]),
                           np.maximum(PIV[1] - ext[:, 2], ext[:, 3] - PIV[1])).max()) + 2   # any rotation
X0, X1 = (W + R, -R) if not LTR else (-R, W + R)
def path(t):
    x = X0 + (X1 - X0) * t / DUR
    y = H * (Y_IN + (Y_OUT - Y_IN) * t / DUR + BOB * np.sin(2 * np.pi * t / (DUR * 0.55) + 0.6))
    return x, y, ROLL * np.sin(2 * np.pi * t / (DUR * 0.41) + 2.0)
print(f"clips {NS} order {[o + 1 for o in ORDER]}, each {[round(s[1], 2) for s in SEG]} s -> {DUR:.2f} s, "
      f"{NF} frames at {FPS} fps; scale {SCALE:.3f} (astronaut about {HEIGHT * H:.0f} px tall), "
      f"speed {abs(X1 - X0) / DUR:.0f} px/s", flush=True)
_tt = np.linspace(0, DUR, 400); _y = np.array([path(t)[1] for t in _tt])
_up, _dn = SCALE * (PIV[1] - ext[:, 2].min()), SCALE * (ext[:, 3].max() - PIV[1])
print(f"vertical: top edge of figure {(_y - _up).min():.0f} .. bottom {(_y + _dn).max():.0f} px of 0 .. {H} (worst case)", flush=True)

def fill(j):
    t = j / FPS
    obj = at(t)
    x, y, r = path(t)
    M = cv2.getRotationMatrix2D((float(PIV[0]), float(PIV[1])), float(r), SCALE)
    M[:, 2] += np.array([x, y]) - PIV
    out = cv2.warpAffine(obj, M, (W, H), flags=cv2.INTER_CUBIC,
                         borderMode=cv2.BORDER_CONSTANT)
    out[..., 3] = np.clip(out[..., 3], 0, 1); out[..., :3] = np.clip(out[..., :3], 0, out[..., 3:])
    return out

# big downscales: prefilter with an area resize first (warpAffine alone would alias)
if SCALE < 0.5:
    def fill(j):
        t = j / FPS
        obj = at(t)
        k = SCALE * 1.6
        obj = cv2.resize(obj, (max(1, int(cw * k)), max(1, int(ch * k))), interpolation=cv2.INTER_AREA)
        x, y, r = path(t)
        M = cv2.getRotationMatrix2D((float(PIV[0] * k), float(PIV[1] * k)), float(r), SCALE / k)
        M[:, 2] += np.array([x, y]) - PIV * k
        out = cv2.warpAffine(obj, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
        out[..., 3] = np.clip(out[..., 3], 0, 1); out[..., :3] = np.clip(out[..., :3], 0, out[..., 3:])
        return out

lo, hi = int(kv.get("lo", 0)), int(kv.get("hi", NF))
if "measure" in flags:                      # motion of the astronaut itself (in place), per output frame
    prev, d = None, []
    for j in range(NF):
        g = cv2.resize(at(j / FPS), (cw // 4, ch // 4), interpolation=cv2.INTER_AREA)
        if prev is not None: d.append(float(np.abs(g - prev).mean()))
        prev = g
    d = np.array(d) * 1000; ts = np.arange(1, NF) / FPS
    joins = [s0 for s0, *_ in SEG[1:]]
    print(f"in-place motion per frame (x1000): median {np.median(d):.2f}, 95th pct {np.percentile(d, 95):.2f}, max {d.max():.2f} at {ts[d.argmax()]:.2f} s")
    for jt in joins:
        w = (ts > jt - 0.4) & (ts < jt + 0.4)
        print(f"  join at {jt:.2f} s: max {d[w].max():.2f}, mean {d[w].mean():.2f}")
    sec = [round(float(d[(ts >= k) & (ts < k + 1)].mean()), 2) for k in range(int(DUR))]
    print("  per second:", sec)
    sys.exit()
if TEST:
    base = OUT.rsplit(".", 1)[0]
    for t in TEST:
        f = fill(int(round(t * FPS))); rgb, a = f[..., :3], f[..., 3:]
        im = np.vstack([rgb, rgb + np.array([0.8, 0, 0], np.float32) * (1 - a)])
        cv2.imwrite(f"{base}_t{t:05.2f}.png", (np.clip(im, 0, 1)[..., ::-1] * 255 + .5).astype(np.uint8))
elif PREVIEW:
    bg = subprocess.Popen(["ffmpeg", "-v", "error", "-stream_loop", "-1", "-i", PREVIEW, "-vf",
                           f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}",
                           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
    for j in range(NF):
        b = np.frombuffer(bg.stdout.read(W * H * 3), np.uint8).reshape(H, W, 3).astype(np.float32) / 255
        f = fill(j)
        if j in (0, NF - 1): print(f"frame {j}: max alpha {f[..., 3].max():.4f}", flush=True)
        o = b * (1 - f[..., 3:]) + f[..., :3]
        enc.stdin.write((np.clip(o, 0, 1) * 255 + .5).astype(np.uint8).tobytes())
    enc.stdin.close(); enc.wait(); bg.kill()
elif "prores" in flags:
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba64le", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "prores_ks", "-profile:v", "4", "-vendor", "apl0",
                            "-alpha_bits", "16", "-pix_fmt", "yuva444p10le",
                            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", OUT],
                           stdin=subprocess.PIPE)
    for j in range(lo, hi):
        f = fill(j); rgb, a = f[..., :3], f[..., 3:]
        if "premult" not in flags:
            rgb = np.where(a > 1e-3, rgb / np.maximum(a, 1e-3), 0)
        enc.stdin.write(to16(np.concatenate([rgb, a], 2)).tobytes())
    enc.stdin.close(); enc.wait()
else:
    dith = dither10(H, W)
    enc = hevc10(W, H, FPS, OUT)
    menc = hevc10(W, H, FPS, OUT.rsplit(".", 1)[0] + "_MATTE." + OUT.rsplit(".", 1)[1]) if "matte" in flags else None
    for j in range(lo, hi):
        f = fill(j); rgb, a = f[..., :3], f[..., 3:]
        enc.stdin.write(to16(rgb + dith * (rgb > 0)).tobytes())
        if menc: menc.stdin.write(to16(np.repeat(a, 3, 2)).tobytes())
    enc.stdin.close(); enc.wait()
    if menc: menc.stdin.close(); menc.wait()
