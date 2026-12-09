"""Alien peek (section 4k): two Flow clips on green screen (A: rising into frame, B: studying the room,
then sinking away) joined into one clip, keyed, retimed to the output frame rate.
The aliens enter and leave through the bottom edge only, so the operator can rotate the clip onto any edge.

usage:
  alien_peek.py CLIP_A CLIP_B OUT W H [preview=BG.mp4] [matte] [prores [premult]] [still=t] [fps=60] [xf=8]

  W H      output frame. Masters keep the source's 16:9 frame (e.g. 3840 2160); the frame is scaled to W.
  preview  W H = screen size; the 16:9 frame is scaled to the screen's width and anchored to the bottom edge,
           composited (solid, with the matte) over the looped star flow preview -> H.264 30 fps CRF 24
  matte    master: H.265 10-bit fill (premultiplied on black) + _MATTE file, for MAKE_PRORES_ALPHA.bat
  prores   master: one ProRes 4444 .mov with alpha (straight; premult for premultiplied)
  still    write a PNG check frame at t seconds over a flat dark colour
  xf       crossfade at the join, in source frames (24 fps)
"""
import sys, os, subprocess, tempfile, numpy as np, cv2
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from enc10 import hevc10, dither10, to16

K_LO, K_HI = 0.08, 0.20   # green difference g - max(r, b): solid at or below K_LO, clear at or above K_HI
PEAK = 0.90               # soft highlight shoulder (LED cap)
SRC_FPS = 24

args = sys.argv[1:]
CA, CB, OUT, W, H = args[0], args[1], args[2], int(args[3]), int(args[4])
kv = dict(a.split("=", 1) for a in args[5:] if "=" in a)
flags = {a for a in args[5:] if "=" not in a}
PREVIEW = kv.get("preview")
FPS = int(kv.get("fps", 30 if PREVIEW else 60))
XF = int(kv.get("xf", 8))


def decode(path):
    p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip().split(",")
    sw, sh = int(p[0]), int(p[1])
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, sh, sw, 3)

fa, fb = decode(CA), decode(CB)
sh, sw = fa.shape[1:3]
NA, NB = len(fa), len(fb)
N = NA + NB - XF                                  # joined length in source frames


def src(i):                                       # joined source frame (uint8 RGB), dissolve across the join
    if i < NA - XF: return fa[i]
    if i >= NA: return fb[i - NA + XF]
    w = (i - (NA - XF) + 1) / (XF + 1); w = w * w * (3 - 2 * w)
    return (fa[i] * (1 - w) + fb[i - NA + XF] * w + .5).astype(np.uint8)


# highest point of the aliens over the whole clip (source rows), from a quick key of every 3rd frame
def top_row():
    t = sh
    for i in range(0, N, 3):
        f = src(i).astype(np.float32) / 255
        a = (f[..., 1] - np.maximum(f[..., 0], f[..., 2])) < (K_LO + K_HI) / 2
        rows = np.nonzero(a.sum(1) > 3)[0]
        if len(rows): t = min(t, rows[0])
    return int(t)

# output scale. Masters: the 16:9 source frame is scaled to the output width (nothing cropped).
# Preview: scaled so the whole clip fits the screen height with a TOPPAD margin above the highest point,
# bottom-anchored and centred left-right (the operator scales/places the real overlay in disguise).
TOPPAD = float(kv.get("toppad", 0.04))
if PREVIEW:
    TOP = top_row()
    k = min(W / sw, H * (1 - TOPPAD) / (sh - TOP))
    print(f"highest point: source row {TOP} of {sh}; preview scale {k:.3f}", flush=True)
else:
    k = W / sw
tw, th = int(round(sw * k)), int(round(sh * k))


def key(f8):                                      # uint8 RGB (source size) -> premultiplied RGB + alpha at tw x th
    f = cv2.resize(f8, (tw, th), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_LANCZOS4).astype(np.float32) / 255
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    s = np.clip((g - np.maximum(r, b) - K_LO) / (K_HI - K_LO), 0, 1); a = 1 - s * s * (3 - 2 * s)
    f[..., 1] = np.minimum(g, np.maximum(r, b))  # despill
    knee = 0.75; over = np.maximum(f - knee, 0)
    f = np.where(f > knee, knee + (PEAK - knee) * (1 - np.exp(-over / (PEAK - knee))), f)
    a = cv2.GaussianBlur(a, (0, 0), max(0.6, 0.6 * k))
    return np.concatenate([np.clip(f, 0, 1) * a[..., None], a[..., None]], 2)


from collections import OrderedDict
kc = OrderedDict()
def K(i):
    if i not in kc:
        kc[i] = key(src(i))
        if len(kc) > 4: kc.popitem(last=False)
    return kc[i]

# optical-flow in-betweens (DIS on a small grey copy of the source), warping the keyed RGBA
dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
gw, gh = 960, int(round(960 * sh / sw))
yy, xx = np.mgrid[0:th, 0:tw].astype(np.float32)
fcache = {}
def flows(i):
    if i not in fcache:
        fcache.clear()
        a = cv2.cvtColor(cv2.resize(src(i), (gw, gh), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY)
        b = cv2.cvtColor(cv2.resize(src(i + 1), (gw, gh), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY)
        s = tw / gw
        fw = cv2.resize(dis.calc(a, b, None), (tw, th)) * s
        bw = cv2.resize(dis.calc(b, a, None), (tw, th)) * s
        fcache[i] = (fw, bw)
    return fcache[i]

def at(tau):
    tau = min(max(tau, 0), N - 1)
    i = min(int(tau), N - 2); a = float(tau - i)
    if a < 1e-3: return K(i)
    if a > 1 - 1e-3: return K(i + 1)
    fw, bw = flows(i)
    A = cv2.remap(K(i), xx - a * fw[..., 0], yy - a * fw[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    B = cv2.remap(K(i + 1), xx - (1 - a) * bw[..., 0], yy - (1 - a) * bw[..., 1], cv2.INTER_LINEAR,
                  borderMode=cv2.BORDER_REPLICATE)
    return (1 - a) * A + a * B

DUR = (N - 1) / SRC_FPS
NF = int(round(DUR * FPS)) + 1
def frame(j): return at(j / FPS * SRC_FPS)
print(f"clips {NA}+{NB} frames, join dissolve {XF}, {DUR:.2f} s = {NF} frames at {FPS} fps, frame {tw}x{th}", flush=True)

lo, hi = int(kv.get("lo", 0)), int(kv.get("hi", NF))

if "still" in kv:
    f = frame(int(round(float(kv["still"]) * FPS))); col = np.array([0.05, 0.02, 0.12], np.float32)
    o = col * (1 - f[..., 3:]) + f[..., :3]
    cv2.imwrite(OUT, cv2.cvtColor((np.clip(o, 0, 1) * 255 + .5).astype(np.uint8), cv2.COLOR_RGB2BGR))
    sys.exit()

if PREVIEW:                                       # frame scaled to the screen width, bottom-anchored
    y0 = H - th; x0 = (W - tw) // 2
    bg = subprocess.Popen(["ffmpeg", "-v", "error", "-stream_loop", "-1", "-i", PREVIEW, "-vf", f"scale={W}:{H},fps={FPS}",
                           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
    for j in range(NF):
        b = np.frombuffer(bg.stdout.read(W * H * 3), np.uint8).reshape(H, W, 3).astype(np.float32) / 255
        f = frame(j)
        ys, ye = max(y0, 0), H; fs = ys - y0
        rgb, a = f[fs:, :, :3], f[fs:, :, 3:]
        b[ys:ye, x0:x0 + tw] = b[ys:ye, x0:x0 + tw] * (1 - a) + rgb
        enc.stdin.write((np.clip(b, 0, 1) * 255 + .5).astype(np.uint8).tobytes())
    enc.stdin.close(); enc.wait(); bg.kill()
elif "prores" in flags:
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba64le", "-s", f"{tw}x{th}",
                            "-r", str(FPS), "-i", "-", "-c:v", "prores_ks", "-profile:v", "4", "-vendor", "apl0",
                            "-alpha_bits", "16", "-pix_fmt", "yuva444p10le",
                            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", OUT],
                           stdin=subprocess.PIPE)
    for j in range(lo, hi):
        f = frame(j); rgb, a = f[..., :3], f[..., 3:]
        if "premult" not in flags:
            rgb = np.where(a > 1e-3, rgb / np.maximum(a, 1e-3), 0)
        enc.stdin.write(to16(np.concatenate([rgb, a], 2)).tobytes())
    enc.stdin.close(); enc.wait()
else:
    dith = dither10(th, tw)
    enc = hevc10(tw, th, FPS, OUT)
    menc = hevc10(tw, th, FPS, OUT.rsplit(".", 1)[0] + "_MATTE." + OUT.rsplit(".", 1)[1]) if "matte" in flags else None
    for j in range(lo, hi):
        f = frame(j); rgb, a = f[..., :3], f[..., 3:]
        enc.stdin.write(to16(rgb + dith * (rgb > 0)).tobytes())
        if menc: menc.stdin.write(to16(np.repeat(a, 3, 2)).tobytes())
    enc.stdin.close(); enc.wait()
    if menc: menc.stdin.close(); menc.wait()
