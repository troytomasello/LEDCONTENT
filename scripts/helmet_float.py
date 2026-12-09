"""Floating helmet overlay: a green-screen clip of an object tumbling in place (a seamless loop),
keyed and floated bottom -> top through a portrait frame, never touching the left or right edge,
so the operator can place the frame anywhere on any screen.

usage:
  helmet_float.py SRC OUT W H [preview=BG.mp4] [test=t1,t2,..] [dur=20] [margin=0.06] [sway=0.035]
                  [roll=5] [size=1] [slow=1] [fps=60] [prores [premult]] [matte] [lo= hi=]

  SRC      green-screen clip, camera locked, last frame flows into the first (tumble loop)
  dur      seconds for the pass: starts fully below the bottom edge, ends fully above the top
  margin   gap kept to the left and right edges, fraction of W (on every frame, at every rotation)
  sway     gentle side-to-side drift, fraction of W (one slow S across the pass)
  roll     gentle 2D rock, +/- degrees (slow, out of step with the sway)
  slow     tumble slower than the source (optical-flow in-betweens); 1 = source speed
  xin/xout horizontal centre of the path at the start / end, fraction of W (default 0.5 / 0.5 = straight up);
           e.g. xin=0.8 xout=0.2 = rises right to left. The margins still hold along the whole path.
  scale    fixed object scale (overrides size), e.g. to match another version's size exactly
  size     object size as a fraction of the largest that fits inside the margins (1 = fill the width;
           v02 = 0.15). It never crosses the sides at any size <= 1.
  preview  composite over a background clip (looped, scaled to W x H) -> H.264 30 fps, CRF 24
  test     write PNG stills at these times (over black | over red) next to OUT
Master: H.265 10-bit fill premultiplied on black (+ `matte` = greyscale _MATTE file), or `prores`
= one ProRes 4444 .mov with alpha (straight colour unless `premult`).
"""
import sys, os, subprocess, tempfile, numpy as np, cv2
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from enc10 import hevc10, dither10, to16

K_LO, K_HI = 0.06, 0.17     # green-difference key: <= K_LO solid, >= K_HI clear (backdrop measures 0.22-0.30)
PEAK = 0.90                 # soft highlight shoulder (LED brightness cap)
SRC_FPS = 24

args = sys.argv[1:]
SRC, OUT, W, H = args[0], args[1], int(args[2]), int(args[3])
kv = dict(a.split("=", 1) for a in args[4:] if "=" in a)
flags = {a for a in args[4:] if "=" not in a}
PREVIEW = kv.get("preview")
TEST = [float(v) for v in kv["test"].split(",")] if "test" in kv else None
DUR = float(kv.get("dur", 20))
MARGIN = float(kv.get("margin", 0.06))
SWAY = float(kv.get("sway", 0.035))
ROLL = float(kv.get("roll", 5))
SIZE = float(kv.get("size", 1.0))   # fraction of the largest size that fits the margins
XIN, XOUT = float(kv.get("xin", 0.5)), float(kv.get("xout", 0.5))
SLOW = float(kv.get("slow", 1))
FPS = int(kv.get("fps", 30 if PREVIEW else 60))

# ---- decode + key once, cache cropped premultiplied RGBA (float16, memory-mapped)
probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0", SRC], capture_output=True, text=True).stdout.strip().split(",")
sw, sh = int(probe[0]), int(probe[1])
tag = f"helm2_{os.path.basename(SRC)}_{os.path.getsize(SRC)}_{K_LO}_{K_HI}"
cdir = os.path.join(tempfile.gettempdir(), tag); os.makedirs(cdir, exist_ok=True)
meta = os.path.join(cdir, "meta.npy")


def key(f):                                   # f: float RGB 0..1 -> premultiplied, despilled, graded RGB + alpha
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    k = g - np.maximum(r, b)
    s = np.clip((k - K_LO) / (K_HI - K_LO), 0, 1); a = 1 - s * s * (3 - 2 * s)
    f = f.copy(); f[..., 1] = np.minimum(g, np.maximum(r, b))           # despill: green never above max(r, b)
    knee = 0.75; over = np.maximum(f - knee, 0)
    f = np.where(f > knee, knee + (PEAK - knee) * (1 - np.exp(-over / (PEAK - knee))), f)
    a = cv2.GaussianBlur(a, (0, 0), 0.6)                                  # soften the 8-bit key edge a touch
    return np.concatenate([f * a[..., None], a[..., None]], 2)


if not os.path.exists(meta):
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                           stdout=subprocess.PIPE)
    raw = os.path.join(cdir, "raw.u8"); n = 0
    with open(raw, "wb") as fo:
        while True:
            b = dec.stdout.read(sw * sh * 3)
            if len(b) < sw * sh * 3: break
            fo.write(b); n += 1
    dec.wait()
    R8 = np.memmap(raw, np.uint8, "r").reshape(n, sh, sw, 3)
    U = np.zeros((sh, sw), np.float32)                                   # union of the alpha over the loop
    for i in range(n):
        U = np.maximum(U, key(R8[i].astype(np.float32) / 255)[..., 3])
    nl, lab, st, _ = cv2.connectedComponentsWithStats((U > 0.01).astype(np.uint8))
    big = st[1:, 4].max()                                                # keep the object, drop backdrop specks
    keep = np.isin(lab, [l for l in range(1, nl) if st[l, 4] > 0.005 * big]).astype(np.uint8)
    keep = cv2.dilate(keep, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    yy, xx = np.where(keep)
    p = 8; y0, y1, x0, x1 = max(0, yy.min() - p), min(sh, yy.max() + p + 1), max(0, xx.min() - p), min(sw, xx.max() + p + 1)
    KM = cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 2)[y0:y1, x0:x1, None]
    C = np.lib.format.open_memmap(os.path.join(cdir, "crop.npy"), "w+", np.float16, (int(n), int(y1 - y0), int(x1 - x0), 4))
    for i in range(n):
        C[i] = key(R8[i, y0:y1, x0:x1].astype(np.float32) / 255) * KM
    C.flush(); del C, R8; os.remove(raw)
    np.save(meta, np.array([n, y0, y1, x0, x1], np.int64))
N, cy0, cy1, cx0, cx1 = (int(v) for v in np.load(meta))
C = np.load(os.path.join(cdir, "crop.npy"), mmap_mode="r")
ch, cw = C.shape[1:3]
if (cy0, cx0, cy1, cx1) == (0, 0, sh, sw) or cx0 == 0 or cy0 == 0 or cx1 == sw or cy1 == sh:
    print("WARNING: keyed object touches the source frame edge", (cy0, cy1, cx0, cx1), flush=True)

# pivot = mean alpha centroid over the loop (the object's own centre, not the crop's)
yy, xx = np.mgrid[0:ch, 0:cw].astype(np.float32)
cents = []
for i in range(0, N, 6):
    a = C[i, ..., 3].astype(np.float32); m = a.sum()
    cents.append(((a * xx).sum() / m, (a * yy).sum() / m))
PIV = np.array(cents).mean(0)
print(f"source {N} frames, crop {cw}x{ch}, centroid drift x {np.ptp(np.array(cents)[:,0]):.1f} "
      f"y {np.ptp(np.array(cents)[:,1]):.1f} px", flush=True)

# ---- optical-flow in-betweens on the keyed loop (frame N-1 flows into frame 0)
dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
fs = 0.5
gw, gh = int(cw * fs), int(ch * fs)
def grey(i):
    c = C[i].astype(np.float32)
    g = cv2.resize(c[..., :3].mean(2) + 0.25 * c[..., 3], (gw, gh), interpolation=cv2.INTER_AREA)
    return np.clip(g * 255, 0, 255).astype(np.uint8)
fcache = {}
def flows(i):
    if i not in fcache:
        fcache.clear()
        a, b = grey(i), grey((i + 1) % N)
        fw, bw = dis.calc(a, b, None), dis.calc(b, a, None)
        fcache[i] = (cv2.resize(fw, (cw, ch)) / fs, cv2.resize(bw, (cw, ch)) / fs)
    return fcache[i]

def at(tau):
    tau = tau % N; i = int(tau); a = float(tau - i); j = (i + 1) % N
    if a < 1e-4: return C[i].astype(np.float32)
    if a > 1 - 1e-4: return C[j].astype(np.float32)
    fw, bw = flows(i)
    A = cv2.remap(C[i].astype(np.float32), xx - a * fw[..., 0], yy - a * fw[..., 1], cv2.INTER_LINEAR,
                  borderMode=cv2.BORDER_CONSTANT)
    B = cv2.remap(C[j].astype(np.float32), xx - (1 - a) * bw[..., 0], yy - (1 - a) * bw[..., 1], cv2.INTER_LINEAR,
                  borderMode=cv2.BORDER_CONSTANT)
    return (1 - a) * A + a * B

# ---- motion: sway and roll as slow sines, rise at constant speed; size fitted to the margins
NF = int(round(DUR * FPS))
def sway(t): return SWAY * W * np.sin(2 * np.pi * t / DUR)                       # one S across the pass
def roll(t): return ROLL * np.sin(2 * np.pi * t / (DUR * 0.62) + 0.9)            # out of step with the sway

# object extents (scale 1, about the pivot) on every output frame, from the nearest source frame's alpha
pts = []
for i in range(N):
    a = C[i, ::2, ::2, 3]
    yy2, xx2 = np.where(a > 0.01)
    pts.append(np.stack([xx2 * 2 - PIV[0], yy2 * 2 - PIV[1]], 1).astype(np.float32))
ts = np.arange(NF) / FPS
ext = np.zeros((NF, 4), np.float32)                                              # xmin xmax ymin ymax
for j, t in enumerate(ts):
    P = pts[int(round(t / SLOW * SRC_FPS)) % N]
    th = np.radians(roll(t)); c, s = np.cos(th), np.sin(th)
    X = P[:, 0] * c + P[:, 1] * s; Y = -P[:, 0] * s + P[:, 1] * c                # cv2 rotation (CCW on screen)
    ext[j] = X.min() - 1, X.max() + 1, Y.min() - 1, Y.max() + 1
sw_t = sway(ts)
cx_t = W * (XIN + (XOUT - XIN) * ts / ts[-1]) + sw_t                             # path centre at each frame
FIT = float(min(((W - MARGIN * W - cx_t) / ext[:, 1]).min(), ((cx_t - MARGIN * W) / -ext[:, 0]).min()))
SCALE = float(kv["scale"]) if "scale" in kv else FIT * SIZE
if SCALE > FIT: print(f"WARNING: scale {SCALE:.3f} is larger than the fit {FIT:.3f}: it will cross the margins", flush=True)
Y0 = H + SCALE * -ext[:, 2].min() + 2           # pivot when the object is fully below the bottom
Y1 = -SCALE * ext[:, 3].max() - 2               # pivot when fully above the top
print(f"scale {SCALE:.3f} = {SIZE} x fit {FIT:.3f} (object up to {SCALE * (ext[:,1]-ext[:,0]).max():.0f} px wide in {W}), "
      f"rise {Y0 - Y1:.0f} px in {DUR:.1f} s = {(Y0 - Y1) / DUR:.0f} px/s, {NF} frames at {FPS} fps", flush=True)


def fill(j):
    t = j / FPS
    obj = at(t / SLOW * SRC_FPS)
    cx = W * (XIN + (XOUT - XIN) * j / (NF - 1)) + sway(t); cy = Y0 + (Y1 - Y0) * (j / (NF - 1))
    M = cv2.getRotationMatrix2D((float(PIV[0]), float(PIV[1])), roll(t), SCALE)
    M[:, 2] += np.array([cx, cy]) - PIV
    out = cv2.warpAffine(obj, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
    out[..., 3] = np.clip(out[..., 3], 0, 1); out[..., :3] = np.clip(out[..., :3], 0, out[..., 3:])
    return out


lo, hi = int(kv.get("lo", 0)), int(kv.get("hi", NF))
if TEST:
    base = OUT.rsplit(".", 1)[0]
    for t in TEST:
        f = fill(int(round(t * FPS))); rgb, a = f[..., :3], f[..., 3:]
        red = np.array([0.8, 0, 0], np.float32)
        im = np.hstack([rgb, rgb + red * (1 - a)])
        cv2.imwrite(f"{base}_t{t:05.2f}.png", (np.clip(im, 0, 1)[..., ::-1] * 255 + .5).astype(np.uint8))
elif PREVIEW:
    bg = subprocess.Popen(["ffmpeg", "-v", "error", "-stream_loop", "-1", "-i", PREVIEW, "-vf",
                           f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}",
                           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
    xr = [W, -1]
    for j in range(NF):
        b = np.frombuffer(bg.stdout.read(W * H * 3), np.uint8).reshape(H, W, 3).astype(np.float32) / 255
        f = fill(j)
        cols = np.where(f[..., 3].max(0) > 0.004)[0]
        if len(cols): xr[0] = min(xr[0], cols[0]); xr[1] = max(xr[1], cols[-1])
        if j in (0, NF - 1): print(f"frame {j}: max alpha {f[..., 3].max():.4f}", flush=True)
        o = b * (1 - f[..., 3:]) + f[..., :3]
        enc.stdin.write((np.clip(o, 0, 1) * 255 + .5).astype(np.uint8).tobytes())
    enc.stdin.close(); enc.wait(); bg.kill()
    print(f"object columns over the whole clip: {xr[0]} .. {xr[1]} of 0 .. {W - 1}", flush=True)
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
