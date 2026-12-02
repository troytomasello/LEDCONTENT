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
WARP = "warp" in FL              # warp-speed transition clip: starts and ends exactly on the star flow loop frame
BASE = int(opt("base", 1))       # star flow speed as a whole multiple of the normal speed (fast star flow = 3); 24 s loop stays seamless
WARPLIKE = WARP or BASE > 1      # fast star flow reuses the warp machinery (streaks at constant speed)
CEILMAP = "ceilingmap" in FL    # master for the ceiling: render the 4800 x 960 strip, rotate (stars move downstage), pack into the 2160 x 3840 map
FLIPX = "flipx" in FL            # preview only: mirror horizontally (e.g. put the DJ end of a ceiling strip on the left)
PXS = opt("pxscale", 0.0)
MAXRATE = opt("maxrate", 0)      # kbps ceiling for the H.265 master (warp: keeps files < 100 MB)        # px constants scale; 0 = W/3840 (main screen). Side previews pass their own.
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


def stars_at(t, u=None):
    u = t / FPS if u is None else u
    z = ZN + (z0 - ZN - V * u) % D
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

    def stars_at(t, u=None):
        u = t / FPS if u is None else u
        phi = (u / 24.0 + off) % 1.0
        x = xl0 - vl * phi * 24.0
        fade = ss(0, .08, phi) * ss(1, .92, phi)
        b = brl * nl ** 1.15 * .30 * fade
        sig = np.maximum(np.clip(.6 * szl * nl ** .7, .6, 3.6) * s, .6)
        return dict(x=x, y=yl, b=b, s=sig, tint=tl, k=kl, ph=pl, amp=al, flare=fll)


# ---- warp: speed profile + streaks (only active with the "warp" flag) -------------------------------------
if WARPLIKE:
    # Event versions (2026-11-30): set the hold at full speed, the ramps, the peak speed and how it ends.
    #   tail=return : starts AND ends exactly on the star flow loop frame (cloud churn and twinkle are held still
    #                 during the clip so their phase matches; stars travel a whole number of loops)
    #   tail=black  : starts on the star flow loop frame, decelerates while fading to black
    HOLD = opt("hold", 14.0)                    # seconds at full speed
    RAMP = opt("ramp", 5.0)                     # seconds to accelerate
    ROUT = opt("rampout", RAMP)                 # seconds to decelerate (longer = more gradual)
    PEAK = opt("peak", 85.0)                    # target peak speed, x the star flow speed
    TAIL = opt("tail", "return")
    FROM = float(opt("from", 1))                # speed the clip starts at (1 = normal star flow, 3 = fast star flow)
    TO = float(opt("to", 1))                    # speed a return clip ends at
    SHUT = opt("shutter", 2.5)                  # streak length in frames of motion
    REF = 85.0                                  # speed that counts as "full warp" for colour / backdrop / extra streaks
    if WARP:
        NCLIP = int(round((RAMP + HOLD + ROUT) * FPS))
        T = NCLIP / FPS
        tt = np.arange(NCLIP) / FPS
        bump = ss(0, RAMP, tt) * ss(T, T - ROUT, tt)
        gshape = 80.0 ** bump - 1               # exponential ramp: speed multiplies steadily, feels like acceleration
        G = gshape.sum() / FPS
        if TAIL == "return":
            BASEL = FROM + (TO - FROM) * ss(T - ROUT, T, tt)    # baseline eases from the start speed to the end speed
            IB = BASEL.sum() / FPS
            ks = [k for k in range(1, 400) if 24.0 * k > IB]
            WRAPS = min(ks, key=lambda k: abs(FROM + 79.0 * (24.0 * k - IB) / G - PEAK))   # whole loops, closest peak
            cfac = (24.0 * WRAPS - IB) / G      # exact: total travel = whole loops, so every star lands back home
            TCLK = np.zeros(NCLIP)              # churn / twinkle clock held at the loop frame
            FADE = np.ones(NCLIP)
        else:
            WRAPS = None
            BASEL = np.full(NCLIP, FROM)
            cfac = (PEAK - FROM) / 79.0
            TCLK = np.arange(NCLIP, dtype=float)    # real time (nothing to return to)
            FADE = 1 - ss(T - ROUT, T - .25, tt)    # fade to black while decelerating; last 0.25 s pure black
        MULT = BASEL + cfac * gshape            # speed multiplier per frame; FROM at the start, TO (or FROM) at the end
        WW = np.clip(np.log(MULT / BASEL) / np.log(REF / BASEL), 0, 1)   # warp amount above the baseline (0 at both ends)
    else:                                       # fast star flow: constant speed BASE, a seamless 24 s loop
        NCLIP = L
        T = NCLIP / FPS
        MULT = np.full(NCLIP, float(BASE))
        BASEL = MULT.copy()
        WW = np.zeros(NCLIP)
        TCLK = np.arange(NCLIP, dtype=float)
        FADE = np.ones(NCLIP)
        TAIL = "loop"
    U = np.concatenate([[0.0], np.cumsum(MULT / FPS)[:-1]])
    print(f"{'warp' if WARP else 'fast star flow'}: {T:.2f} s, start {MULT[0]:.2f}x, end {MULT[-1]:.2f}x, peak {MULT.max():.1f}x, "
          f"warp amount max {WW.max():.2f}, loops travelled {(U[-1] + MULT[-1] / FPS) / 24:.3f}, tail={TAIL}", flush=True)
    WPAL = np.array([[1, 1, 1], [.55, .8, 1], [.25, .95, .9], [.35, .55, 1], [.82, .95, 1]], np.float32)
    wr = np.random.default_rng(1234)            # separate generator: star flow stars are untouched
    if LATERAL:
        NX = int(NL * 1.2)
        xz = wr.uniform(2.0, 10.0, NX); xv = 385.0 * SPEED * s / xz; xoff = wr.uniform(0, 1, NX)
        xy = wr.uniform(-.02, 1.02, NX) * H; xx0 = wr.uniform(0, 1, NX) * (W + xv * 24) + 4 * s
        xn = 10.0 / xz; xbr = .25 + 1.0 * wr.random(NX) ** 3; xsz = wr.uniform(.65, 1.0, NX)
        WT_main = WPAL[wr.integers(len(WPAL), size=NL)]
    else:
        NX = N
        xz0 = wr.uniform(ZN, ZF, NX); xsx = wr.uniform(-xr, xr, NX) * ZF; xsy = wr.uniform(-yr, yr, NX) * ZF
        xbr = .25 + 1.0 * wr.random(NX) ** 3; xsz = wr.uniform(.65, 1.0, NX)
        WT_main = WPAL[wr.integers(len(WPAL), size=N)]
    WT_x = WPAL[wr.integers(len(WPAL), size=NX)]
    TINT_MAIN = tl if LATERAL else tint

    def model(u, du, extra):
        """Head position/brightness of every star at travel u, plus a sampler along its trail (k = 0 head .. 1 tail)."""
        if not LATERAL:
            z0_, sx_, sy_, br_, sz_ = (xz0, xsx, xsy, xbr, xsz) if extra else (z0, sx0, sy0, bright, size)
            z = ZN + (z0_ - ZN - V * u) % D
            near = ZF / z
            b = br_ * near ** 1.15 * .30 * ss(ZF, ZF - 2.5, z) * ss(ZN, ZN + 1.2, z)
            sig = np.maximum(np.clip(.6 * sz_ * near ** .7, .6, 3.6) * s, .6)
            kmax = np.clip((ZF - z) / max(V * du, 1e-9), 0, 1)          # trail can't reach past the far plane
            def pos(k, i):
                zs = z[i] + V * du * k
                return W / 2 + F * sx_[i] / zs, H / 2 + F * sy_[i] / zs
            return W / 2 + F * sx_ / z, H / 2 + F * sy_ / z, b, sig, kmax, pos
        z_, v_, off_, y_, x0_, n_, br_, sz_ = (xz, xv, xoff, xy, xx0, xn, xbr, xsz) if extra else (zl, vl, off, yl, xl0, nl, brl, szl)
        phi = (u / 24.0 + off_) % 1.0
        b = br_ * n_ ** 1.15 * .30 * ss(0, .08, phi) * ss(1, .92, phi)
        sig = np.maximum(np.clip(.6 * sz_ * n_ ** .7, .6, 3.6) * s, .6)
        kmax = np.clip(phi * 24.0 / max(du, 1e-9), 0, 1)                 # trail can't reach back before the star's birth
        def pos(k, i):
            return x0_[i] - v_[i] * 24.0 * (phi[i] - du * k / 24.0), y_[i]
        return x0_ - v_ * 24.0 * phi, y_, b, sig, kmax, pos

    def bsplat(acc, xs, ys, wgt, col):
        x0i = np.floor(xs).astype(np.int64); y0i = np.floor(ys).astype(np.int64)
        fx = (xs - x0i).astype(np.float32); fy = (ys - y0i).astype(np.float32)
        for ddx, ddy, ww in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
            xi, yi = x0i + ddx, y0i + ddy
            ok = (xi >= 0) & (xi < W) & (yi >= 0) & (yi < H)
            flat = (yi * W + xi)[ok]; wv = (wgt * ww)[ok]
            for c in range(3):
                acc[c] += np.bincount(flat, wv * col[ok, c], minlength=H * W)

    def streaks(u, du, w):
        acc = [np.zeros(H * W, np.float64) for _ in range(3)]
        for extra in (False, True):
            hx, hy, b, sig, kmax, pos = model(u, du, extra)
            amp = b * (w ** 1.3 if extra else 1.0)
            idx = np.arange(len(b))
            tx, ty = pos(kmax, idx)
            ln = np.hypot(tx - hx, ty - hy)
            keep = (amp > .002) & (ln > .5) & (np.maximum(hx, tx) > -2) & (np.minimum(hx, tx) < W + 2) \
                   & (np.maximum(hy, ty) > -2) & (np.minimum(hy, ty) < H + 2)
            idx = idx[keep]
            if not len(idx): continue
            n = np.clip(np.ceil(ln[idx] / .8), 1, 2500).astype(np.int64)
            rep = np.repeat(idx, n)
            j = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)
            frac = (j + .5) / np.repeat(n, n)
            xs, ys = pos(frac * kmax[rep], rep)
            wgt = amp[rep] * (1 - frac) ** 1.3 * .8 * np.minimum(1.0, ln[rep] / 3.0)
            base = (TINT_MAIN if not extra else WT_x)[rep]
            col = base * (1 - w) + (WT_main if not extra else WT_x)[rep] * w
            bsplat(acc, xs, ys, wgt, col.astype(np.float32))
        lay = np.stack([a.reshape(H, W) for a in acc], -1).astype(np.float32)
        lay = cv2.GaussianBlur(lay, (0, 0), max(.5, .7 * s))
        return lay + .55 * cv2.GaussianBlur(lay, (0, 0), 1 + 5 * s)

    RR = np.hypot((xx - W / 2) / (H * .55), (yy - H / 2) / (H * .55))
    CGLOW = np.exp(-RR ** 2)[..., None] * np.array([.75, .9, 1.0], np.float32)

DITH = dither10(H, W)


def frame(t):
    ph = 2 * np.pi * (TCLK[t] if WARPLIKE else t) / L
    c, sn = float(np.cos(ph)), float(np.sin(ph))
    dx = AMP * cmask * (wf[0] * c + wf[1] * sn)
    dy = AMP * .7 * cmask * (wf[2] * c + wf[3] * sn)
    out = cv2.remap(plate, xx + dx, yy + dy, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    if not WARPLIKE:
        S = stars_at(t)
        splat(out, S, S["x"].copy(), ph, K=13)
        return tone(out) + DITH
    u, w = float(U[t]), float(WW[t]); du = (float(MULT[t]) - 1) * SHUT / FPS
    if w > 0:                                                   # backdrop: motion blur, dim and cool toward blue
        if LATERAL:
            k = int(1 + 70 * s * w * 4)
            blur = cv2.blur(out, (k, 1))
        else:
            blur = np.zeros_like(out)
            for zf in range(8):                                  # radial zoom blur, zooming IN so edges stay filled
                sc = 1 + .012 * zf * w
                M = np.float32([[sc, 0, W / 2 * (1 - sc)], [0, sc, H / 2 * (1 - sc)]])
                blur += cv2.warpAffine(out, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT) / 8
        out = out * (1 - w) + blur * w
        lum = (out @ np.array([.3, .55, .15], np.float32))[..., None]
        out = out * (1 - .6 * w) + lum * np.array([.35, .62, 1.0], np.float32) * (.45 * w)
        if not LATERAL:
            out = out + CGLOW * (.22 * w ** 1.5)
    S = stars_at(t, u)
    S["tint"] = (S["tint"] * (1 - w) + WT_main * w).astype(np.float32)
    splat(out, S, S["x"].copy(), ph, K=13)
    if w > 0:
        hx, hy, b, sig, kmax, pos = model(u, du, True)
        X = dict(x=hx, y=hy, b=b * w ** 1.3, s=sig, tint=WT_x, k=np.full(len(b), 3), ph=np.zeros(len(b)),
                 amp=np.zeros(len(b)), flare=np.zeros(len(b), bool))
        splat(out, X, hx.copy(), ph, K=13)
    if w > 0 or du > 0:                                         # streaks wherever stars move faster than 1x
        out = out + streaks(u, du, w)
    return np.clip(tone(out) + DITH, 0, None) * float(FADE[t])


NOUT = NCLIP if WARPLIKE else L
LO, HI = opt("lo", 0), opt("hi", 0) or NOUT   # render a frame range (chunked masters survive restarts)
if TEST:
    for t in (0, NOUT // 3, NOUT - 1):
        cv2.imwrite(OUTF.replace(".mp4", f"_{t:04d}.png"), cv2.cvtColor((np.clip(frame(t), 0, 1) * 255 + .5).astype(np.uint8), cv2.COLOR_RGB2BGR))
    a, b, c2 = frame(NOUT - 1), frame(0), frame(1)
    print("seam %.4f normal %.4f" % (np.abs(a - b).mean(), np.abs(b - c2).mean())); sys.exit()

tmp = OUTF + ".tmp.mp4"
if PREVIEW:
    import subprocess
    e = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                          "-pix_fmt", "yuv420p", "-movflags", "+faststart", tmp], stdin=subprocess.PIPE)
    for t in range(LO, HI):
        fr = frame(t)
        if FLIPX: fr = fr[:, ::-1]
        e.stdin.write(np.ascontiguousarray((np.clip(fr, 0, 1) * 255 + .5).astype(np.uint8)).tobytes())
elif CEILMAP:
    from ceiling_map import pack, CW, CH
    assert (W, H) == (4800, 960), "ceilingmap expects the physical strip size 4800 960"
    e = hevc10(CW, CH, FPS, tmp, MAXRATE)
    for t in range(LO, HI):
        fr = np.ascontiguousarray(cv2.rotate(frame(t), cv2.ROTATE_90_COUNTERCLOCKWISE))   # 960 x 4800, top = upstage, stars move down
        e.stdin.write(to16(pack(fr)).tobytes())
        if t % 240 == 0: print(t, flush=True)
else:
    e = hevc10(W, H, FPS, tmp, MAXRATE)
    for t in range(LO, HI):
        e.stdin.write(to16(frame(t)).tobytes())
        if t % 240 == 0: print(t, flush=True)
e.stdin.close(); assert e.wait() == 0
os.rename(tmp, OUTF); print("DONE")
