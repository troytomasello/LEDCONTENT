"""Star flow: a nearly-still nebula backdrop with a real 3D star field drifting slowly toward camera.
Stars live in a depth volume that wraps exactly once per loop => perfectly seamless, no crossfade.
usage: starflow.py BG_IMAGE OUT.mp4 W H [fps=60] [preview] [test] [speed=1.0] [count=1.0]
  preview -> H.264 8-bit (small review copy); otherwise H.265 10-bit master via enc10.
"""
import os, sys, numpy as np, cv2
args = sys.argv[1:]
sys.argv = ["x"]
HERE = os.path.dirname(os.path.abspath(__file__))
__file__ = os.path.join(HERE, "render2.py")
exec(open(__file__).read().split("# ---------------- build world")[0])   # fbm, ss, splat, tone (defines its own W/H/FPS/OUT)
# --- our settings are parsed AFTER the shared code so nothing gets overwritten ---
BG, OUTF, W, H = args[0], args[1], int(args[2]), int(args[3])
FL = args[4:]
opt = lambda k, d: type(d)([f.split("=")[1] for f in FL if f.startswith(k + "=")][0]) if any(f.startswith(k + "=") for f in FL) else d
FPS = opt("fps", 60); SPEED = opt("speed", 1.0); COUNT = opt("count", 1.0)
PREVIEW, TEST = "preview" in FL, "test" in FL
LATERAL = "lateral" in FL        # side screens: stars glide right->left instead of toward camera
CEILMAP = "ceilingmap" in FL    # master for the ceiling: render the 4800 x 960 strip, rotate (stars move downstage), pack into the 2160 x 3840 map
FLIPX = "flipx" in FL            # preview only: mirror horizontally (e.g. put the DJ end of a ceiling strip on the left)
PXS = opt("pxscale", 0.0)        # px constants scale; 0 = W/3840 (main screen). Side previews pass their own.
sys.path.insert(0, HERE)
from enc10 import hevc10, dither10, to16

L = 24 * FPS                                 # 24 s loop
s = PXS if PXS else W / 3840.0             # px constants are written for full-res pixels (main screen pitch)
rng = np.random.default_rng(7)

# ---- backdrop: the supplied image, with very gentle periodic cloud churn ---------------------------
img = cv2.cvtColor(cv2.imread(BG), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
if W / H > img.shape[1] / img.shape[0] * 1.05:          # much wider target (side strip): use a centred horizontal band
    bh = int(round(img.shape[1] * H / W)); y0 = (img.shape[0] - bh) // 2
    img = img[y0:y0 + bh]
plate = cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA if img.shape[1] > W else cv2.INTER_LANCZOS4)
Lum = plate @ np.array([.3, .55, .15], np.float32)
# keep the image's own stars from wobbling: no churn on small bright points
th = cv2.morphologyEx(Lum, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(3, int(11 * s) | 1),) * 2))
starmask = np.clip(cv2.GaussianBlur((th > .06).astype(np.float32), (0, 0), max(1., 4 * s)) * 4, 0, 1)
cloud = np.clip(cv2.GaussianBlur(plate.max(2) - plate.min(2), (0, 0), 20 * s) / .25, 0, 1)   # saturated gas
cmask = (.35 + .65 * cloud) * (1 - starmask)
wf = [cv2.GaussianBlur(fbm(H, W, 2.3, 300 + i, lowcut=.6) - .5, (0, 0), 24 * s) for i in range(4)]
wf = [f / (np.abs(f).max() + 1e-6) for f in wf]
AMP = 9.0 * s                                # px of churn
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

# ---- 3D star field -----------------------------------------------------------------------------------
F = 0.55 * W                                 # focal length (px)
ZN, ZF = 1.6, 12.0                           # near / far planes (wrap distance D)
D = ZF - ZN
V = SPEED * D / 24.0                         # depth units per second: exactly one wrap per 24 s loop
N = int(3400 * COUNT)                         # same scene at every resolution
xr, yr = (W / 2) / F * 1.15, (H / 2) / F * 1.15
z0 = rng.uniform(ZN, ZF, N)
sx0 = rng.uniform(-xr, xr, N) * ZF            # lateral position (world); uniform on screen at the far plane
sy0 = rng.uniform(-yr, yr, N) * ZF
bright = (.25 + 1.0 * rng.random(N) ** 3)
size = rng.uniform(.65, 1.0, N)
tints = np.array([[1, 1, 1], [1, .82, .95], [.82, .86, 1], [1, .72, .9], [.78, .9, 1], [.95, .86, 1]], np.float32)
tint = tints[rng.integers(len(tints), size=N)]
tw_k = rng.integers(2, 7, N); tw_ph = rng.uniform(0, 2 * np.pi, N); tw_a = rng.uniform(0, .3, N)
flare = rng.random(N) < .015


def stars_at(t):
    z = ZN + (z0 - ZN - V * (t / FPS)) % D
    px = W / 2 + F * sx0 / z
    py = H / 2 + F * sy0 / z
    near = ZF / z                                       # 1 at the far plane, ~7.5 at the near plane
    fade = ss(ZF, ZF - 2.5, z) * ss(ZN, ZN + 1.2, z)    # fade in from the distance, out before the camera
    b = bright * near ** 1.15 * .30 * fade
    sig = np.maximum(np.clip(.6 * size * near ** .7, .6, 3.6) * s, .6)     # px; >=0.6 so tiny stars never shimmer
    return dict(x=px, y=py, b=b, s=sig, tint=tint, k=tw_k, ph=tw_ph, amp=tw_a, flare=flare & (near > 2.2))


# ---- lateral variant: each star lives exactly one loop (fade in, glide left, fade out) => seamless, no tiling
if LATERAL:
    NL = int(480 * COUNT)                               # same star density as the main screen
    zl = rng.uniform(2.0, 10.0, NL)
    vl = 385.0 * SPEED * s / zl                                  # px/s: ~38 (far) .. 190 (near); median ~55 at full res, matching the main screen
    off = rng.uniform(0, 1, NL)
    yl = rng.uniform(-.02, 1.02, NL) * H
    xl0 = rng.uniform(0, 1, NL) * (W + vl * 24) + 4 * s  # start so the whole glide can overlap the screen
    nl = 10.0 / zl                                       # 1 (far) .. 5 (near)
    brl = (.25 + 1.0 * rng.random(NL) ** 3); szl = rng.uniform(.65, 1.0, NL)
    tl = tints[rng.integers(len(tints), size=NL)]
    kl = rng.integers(2, 7, NL); pl = rng.uniform(0, 2 * np.pi, NL); al = rng.uniform(0, .3, NL)
    fll = (rng.random(NL) < .015) & (nl > 2.2)

    def stars_at(t):
        phi = (t / L + off) % 1.0
        x = xl0 - vl * phi * 24.0
        fade = ss(0, .08, phi) * ss(1, .92, phi)
        b = brl * nl ** 1.15 * .30 * fade
        sig = np.maximum(np.clip(.6 * szl * nl ** .7, .6, 3.6) * s, .6)
        return dict(x=x, y=yl, b=b, s=sig, tint=tl, k=kl, ph=pl, amp=al, flare=fll)

DITH = dither10(H, W)


def frame(t):
    ph = 2 * np.pi * t / L
    c, sn = float(np.cos(ph)), float(np.sin(ph))
    dx = AMP * cmask * (wf[0] * c + wf[1] * sn)
    dy = AMP * .7 * cmask * (wf[2] * c + wf[3] * sn)
    out = cv2.remap(plate, xx + dx, yy + dy, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    S = stars_at(t)
    splat(out, S, S["x"].copy(), ph, K=13)
    out = tone(out) + DITH
    return out


if TEST:
    for t in (0, L // 3, L - 1):
        cv2.imwrite(OUTF.replace(".mp4", f"_{t:04d}.png"), cv2.cvtColor((np.clip(frame(t), 0, 1) * 255 + .5).astype(np.uint8), cv2.COLOR_RGB2BGR))
    a, b, c2 = frame(L - 1), frame(0), frame(1)
    print("seam %.4f normal %.4f" % (np.abs(a - b).mean(), np.abs(b - c2).mean())); sys.exit()

tmp = OUTF + ".tmp.mp4"
if PREVIEW:
    import subprocess
    e = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                          "-pix_fmt", "yuv420p", "-movflags", "+faststart", tmp], stdin=subprocess.PIPE)
    for t in range(L):
        fr = frame(t)
        if FLIPX: fr = fr[:, ::-1]
        e.stdin.write(np.ascontiguousarray((np.clip(fr, 0, 1) * 255 + .5).astype(np.uint8)).tobytes())
elif CEILMAP:
    from ceiling_map import pack, CW, CH
    assert (W, H) == (4800, 960), "ceilingmap expects the physical strip size 4800 960"
    e = hevc10(CW, CH, FPS, tmp)
    for t in range(L):
        fr = np.ascontiguousarray(cv2.rotate(frame(t), cv2.ROTATE_90_COUNTERCLOCKWISE))   # 960 x 4800, top = upstage, stars move down
        e.stdin.write(to16(pack(fr)).tobytes())
        if t % 240 == 0: print(t, flush=True)
else:
    e = hevc10(W, H, FPS, tmp)
    for t in range(L):
        e.stdin.write(to16(frame(t)).tobytes())
        if t % 240 == 0: print(t, flush=True)
e.stdin.close(); assert e.wait() == 0
os.rename(tmp, OUTF); print("DONE")
