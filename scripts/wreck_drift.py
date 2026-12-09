"""Wreckage drift-by overlay (section 4i): a Veo clip of an object tumbling in place on black,
slid slowly top -> bottom across one screen, entering and leaving fully off-screen.

usage:
  wreck_drift.py SRC OUT W H [preview=BG.mp4] [matte] [slow=1] [size=0.40] [start=0.58] [aim=1,1] [spin=3] [comp=over|screen] [fps=60] [lo= hi=]

  SRC      the Veo clip (object on black, camera locked)
  preview  composite with Screen over a star flow preview (looped) -> H.264 30 fps, CRF 24
  matte    (master only) also write OUT with _MATTE before the extension: greyscale matte
  slow     time stretch of the source (optical-flow in-betweens); the clip lasts src_len * slow
  size     object height as a fraction of the screen height (OBJ_FRAC = object height / source height)
  start    horizontal centre of the source frame as it enters (fully above the top edge), fraction of width
  aim      a point (fractions of width, height) the straight path heads toward; 1,1 = bottom-right corner.
           The path starts with the frame fully above the screen and ends when it is fully off the bottom
           or the right edge, at constant speed over the clip.
  spin     gentle in-screen 2D rotation, degrees per second (positive = counterclockwise), about the frame centre
  comp     preview composite: over (solid, uses the matte; default) or screen (no matte, see-through)
Without preview it writes an H.265 10-bit master: fill premultiplied on black (works on its own with Screen);
`matte` also writes the matching greyscale matte for a solid (over) composite in disguise.
`prores` instead writes one ProRes 4444 .mov with alpha (10-bit 4:4:4 + 16-bit alpha), straight
(unpremultiplied) colour by default; add `premult` for premultiplied colour.

Matte: a soft brightness key for debris and edges, plus a solid silhouette (threshold, closed, holes filled)
so the hull and its dark torn-open interior stay opaque instead of showing the stars through.
"""
import sys, subprocess, numpy as np, cv2
from scipy.ndimage import binary_fill_holes
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from enc10 import hevc10, dither10, to16

OBJ_FRAC = 0.67      # the main object's height / source frame height (torn module clip, measured)
EDGE = 0.08          # soft fade at the source frame's borders (debris touching the edge), fraction of height
BLACK = 0.018        # source black floor removed (grain at ~1-3/255 would lift a rectangle under Screen)
PEAK = 0.90          # soft highlight shoulder: output tops out here (LED brightness cap)
SRC_FPS = 24

args = sys.argv[1:]
SRC, OUT, W, H = args[0], args[1], int(args[2]), int(args[3])
kv = dict(a.split("=", 1) for a in args[4:] if "=" in a)
flags = {a for a in args[4:] if "=" not in a}
PREVIEW = kv.get("preview")
SLOW = float(kv.get("slow", 1))
SIZE = float(kv.get("size", 0.40))
START = float(kv.get("start", 0.58))
AIM = [float(v) for v in kv.get("aim", "1,1").split(",")]
SPIN = float(kv.get("spin", 3))
COMP = kv.get("comp", "over")
FPS = int(kv.get("fps", 30 if PREVIEW else 60))

# ---- source frames, scaled to their size on screen
fh = SIZE / OBJ_FRAC * H                      # source frame height in screen px
probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0", SRC], capture_output=True, text=True).stdout.strip().split(",")
sw, sh = int(probe[0]), int(probe[1])
k = fh / sh
tw, th = int(round(sw * k)), int(round(sh * k))
# decode once to a memory-mapped file (a full-res clip is several GB in RAM)
import os, tempfile
cache = os.path.join(tempfile.gettempdir(), f"wreck_{os.path.basename(SRC)}_{tw}x{th}.u16")
nfr = int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                          "stream=nb_read_packets", "-of", "csv=p=0", SRC], capture_output=True, text=True).stdout)
fsz = th * tw * 3 * 2
if not (os.path.exists(cache) and os.path.getsize(cache) == nfr * fsz):
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-an", "-vf", f"scale={tw}:{th}:flags=lanczos",
                            "-f", "rawvideo", "-pix_fmt", "rgb48le", "-"], stdout=subprocess.PIPE)
    with open(cache + ".part", "wb") as fo:
        while True:
            b = dec.stdout.read(fsz)
            if len(b) < fsz: break
            fo.write(b)
    dec.wait(); os.replace(cache + ".part", cache)
fr = np.memmap(cache, np.uint16, "r").reshape(-1, th, tw, 3)
N = len(fr)

# border fade (smooth) so debris isn't sliced by the frame edge
e = max(2.0, EDGE * th)
yy, xx = np.mgrid[0:th, 0:tw].astype(np.float32)
d = np.minimum(np.minimum(xx, tw - 1 - xx), np.minimum(yy, th - 1 - yy)) / e
s = np.clip(d, 0, 1); edge = (s * s * (3 - 2 * s))[..., None]


def grade(f):
    f = np.clip((f - BLACK) / (1 - BLACK), 0, None)
    knee = 0.75                                   # linear below, soft shoulder to PEAK above
    over = np.maximum(f - knee, 0)
    return np.where(f > knee, knee + (PEAK - knee) * (1 - np.exp(-over / (PEAK - knee))), f)


px = th / 1080 * 1.0                              # one source pixel in working pixels
kclose = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(3, int(9 * px) | 1),) * 2)
# matte controls (v04, after Troy saw black fringes over blue):
#  KLO/KHI  soft brightness key: clear at or below KLO, solid at or above KHI (dark edge pixels go see-through)
#  THR      brightness that counts as "object" for the solid silhouette
#  CHOKE    the solid silhouette is shrunk by this many source pixels, so its edge sits inside the object
#           and the soft key alone decides the outline (dark rims fade instead of staying opaque)
KLO, KHI = float(kv.get("klo", 0.02)), float(kv.get("khi", 0.12))
THR = float(kv.get("thr", 0.035))
CHOKE = float(kv.get("choke", 0))
#  SOLID    which shapes get the solid (hole-filled) silhouette: all (v03), module (only the largest shape,
#           so dark bits inside loose debris stay see-through) or none (brightness key only: every pure black
#           area goes clear, including the module's torn-open interior)
SOLID = kv.get("solid", "all")
kchoke = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(1, int(2 * CHOKE * px) | 1),) * 2) if CHOKE > 0 else None
def matte(g):
    l = g.max(2)
    soft = np.clip((l - KLO) / (KHI - KLO), 0, 1); soft = soft * soft * (3 - 2 * soft)
    hard = (l > THR).astype(np.uint8)
    hard = cv2.morphologyEx(hard, cv2.MORPH_CLOSE, kclose)
    if SOLID == "none":
        return soft
    if SOLID == "module":
        n, lab, st, _ = cv2.connectedComponentsWithStats(hard, connectivity=8)
        if n > 1:
            hard = (lab == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))).astype(np.uint8)
    solid = binary_fill_holes(hard).astype(np.uint8)
    if kchoke is not None:
        solid = cv2.erode(solid, kchoke)
    solid = cv2.GaussianBlur(solid.astype(np.float32), (0, 0), max(0.6, 1.2 * px))
    return np.maximum(soft, solid)


from collections import OrderedDict
src = OrderedDict()
def S(i):                                          # premultiplied RGB + alpha, border-faded (small LRU cache)
    if i not in src:
        g = grade(fr[i].astype(np.float32) / 65535)
        a = matte(g)[..., None]
        src[i] = np.concatenate([np.minimum(g, a), a], 2) * edge
        if len(src) > 4: src.popitem(last=False)
    return src[i]

# ---- optical-flow in-betweens (as flowloop.py), flow on a half-size grey copy
dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
fs = 0.5 if th > 400 else 1.0
gw, gh = int(tw * fs), int(th * fs)
def grey(i):
    g = cv2.resize(fr[i], (gw, gh), interpolation=cv2.INTER_AREA).astype(np.float32).mean(2) / 257
    return g.astype(np.uint8)
fcache = {}
def flows(i):
    if i not in fcache:
        fcache.clear()
        a, b = grey(i), grey(i + 1)
        fw, bw = dis.calc(a, b, None), dis.calc(b, a, None)
        if fs != 1:
            fw = cv2.resize(fw, (tw, th)) / fs; bw = cv2.resize(bw, (tw, th)) / fs
        fcache[i] = (fw, bw)
    return fcache[i]

def at(tau):                                       # tau in source frames
    tau = min(max(tau, 0), N - 1)
    i = min(int(tau), N - 2); a = float(tau - i)
    if a < 1e-4: return S(i)
    if a > 1 - 1e-4: return S(i + 1)
    fw, bw = flows(i)
    A = cv2.remap(S(i), xx - a * fw[..., 0], yy - a * fw[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    B = cv2.remap(S(i + 1), xx - (1 - a) * bw[..., 0], yy - (1 - a) * bw[..., 1], cv2.INTER_LINEAR,
                  borderMode=cv2.BORDER_CONSTANT)
    return (1 - a) * A + a * B

# ---- timing and path: straight line, constant speed, from fully above the top edge to fully off-screen
DUR = (N - 1) / SRC_FPS * SLOW
NF = int(round(DUR * FPS))
# radius (about the frame centre) that holds all visible content in any frame, at any rotation
_r = np.hypot(xx - tw / 2, yy - th / 2)
R = max(float(_r[S(i)[..., 3] > 0.004].max(initial=0)) for i in range(0, N, 12)) + 2
P0 = np.array([START * W, -R])                              # frame centre at entry (fully above the top)
dv = np.array([AIM[0] * W, AIM[1] * H]) - P0               # centre line passes through the aim point
dv /= np.linalg.norm(dv)
# distance until the frame is fully off the bottom (or fully off the right/left side)
cands = [(H + 2 * R) / dv[1] if dv[1] > 0 else np.inf]
if dv[0] > 0: cands.append((W + R - P0[0]) / dv[0])
if dv[0] < 0: cands.append((-R - P0[0]) / dv[0])
DIST = min(cands)

def fill(j):                                                # -> premultiplied RGB + alpha on the screen
    t = j / FPS
    obj = at(t / SLOW * SRC_FPS)
    c = P0 + dv * DIST * (j / (NF - 1))
    M = cv2.getRotationMatrix2D((tw / 2, th / 2), SPIN * (t - DUR / 2), 1.0)
    M[:, 2] += c - np.array([tw / 2, th / 2])
    return cv2.warpAffine(obj, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)

lo, hi = int(kv.get("lo", 0)), int(kv.get("hi", NF))
print(f"source {N} frames {tw}x{th} on screen, {DUR:.2f} s = {NF} frames at {FPS} fps, "
      f"path {DIST:.0f} px at {np.degrees(np.arctan2(dv[1], dv[0])):.0f} deg, speed {DIST / DUR:.1f} px/s", flush=True)

if "still" in kv:                                          # check frame over a flat colour, cropped to the object
    j = int(round(float(kv["still"]) * FPS)); col = np.array([0.0, 0.6, 1.0], np.float32)
    f = fill(j); rgb, a = f[..., :3], f[..., 3:]
    o = col * (1 - a) + rgb
    ys, xs = np.nonzero(a[..., 0] > 0.01)
    y0, y1, x0_, x1 = max(ys.min() - 20, 0), ys.max() + 20, max(xs.min() - 20, 0), xs.max() + 20
    cv2.imwrite(OUT, cv2.cvtColor((np.clip(o[y0:y1, x0_:x1], 0, 1) * 255 + .5).astype(np.uint8), cv2.COLOR_RGB2BGR))
    sys.exit()

if PREVIEW:
    bg = subprocess.Popen(["ffmpeg", "-v", "error", "-stream_loop", "-1", "-i", PREVIEW, "-vf", f"scale={W}:{H},fps={FPS}",
                           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
    for j in range(NF):
        b = np.frombuffer(bg.stdout.read(W * H * 3), np.uint8).reshape(H, W, 3).astype(np.float32) / 255
        f = fill(j); rgb, a = f[..., :3], f[..., 3:]
        o = b * (1 - a) + rgb if COMP == "over" else 1 - (1 - b) * (1 - rgb)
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
    menc = None
    if "matte" in flags:
        mpath = OUT.rsplit(".", 1)[0] + "_MATTE." + OUT.rsplit(".", 1)[1]
        menc = hevc10(W, H, FPS, mpath)
    for j in range(lo, hi):
        f = fill(j); rgb, a = f[..., :3], f[..., 3:]
        enc.stdin.write(to16(rgb + dith * (rgb > 0)).tobytes())
        if menc:
            menc.stdin.write(to16(np.repeat(a, 3, 2)).tobytes())
    enc.stdin.close(); enc.wait()
    if menc: menc.stdin.close(); menc.wait()
