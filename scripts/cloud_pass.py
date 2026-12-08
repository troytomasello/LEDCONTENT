"""Ice cloud field fly-through (v03): Easter-egg OVERLAY (cloud on black, for a Screen/Add layer).
The whole screen fills with teal ice clouds at many depths from the first seconds; we fly forward at a steady speed
and they come at us and stream past on every side until the field thins out.
  - Main area: Troy's looping AI clips of morphing ice clouds (frames=DIR1,DIR2), each instance started at a
    different point in the loop, mirrored / rolled / sized differently.
  - Outer areas and far depth: PROCEDURAL soft nebula puffs (cheap, generated once, no source resolution limit),
    with one or two video clouds peppered in.
Ceiling and house left: clouds whose path leaves the main screen through the top cross the ceiling, those that
leave through the left edge cross house left. There we are inside the cloud: drawn much larger than the surface,
softened, swelling as it goes by.

usage: cloud_pass.py OUT.mp4 SURFACE W H frames=DIR1,DIR2 [fps=60] [preview] [lo= hi=] [tex=1.0]
       cloud_pass.py OUT.mp4 allscreens BG_A BG_B BG_CEIL frames=DIR1,DIR2 [tex=0.5] [lo= hi=] [test times=..]
SURFACE = A | B | CEIL | CEILMAP (give 960 4800).  Each DIR holds one clip as numbered PNGs.
"""
import os, sys, glob, subprocess, numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ice_field import ss, surface, tone, u8, enc264, A_HALF, C_L

LEAD = 4.0               # s: the whole field starts this much further away (v04: gentler opening); the rest is v03, 4 s later
CLIP_S = 38.0 + LEAD
FADE_IN, FADE_OUT = 5.0, 3.0
V = 3000.0               # steady flight speed, world units (A pixels at the screen plane) per second
D_FAR = 42000.0          # clouds fade up out of the distance from here (14 s before they reach us)
LAST_Z = V * (38.0 - 7)        # nothing new arrives after this: the field thins out before the fade
N_VIDEO, N_PROC = 15, 60
SRC_FPS, RATE = 24.0, 1.0
GAIN, PROC_GAIN = 0.7, 0.45
# ceiling / house left: inside the cloud
SIDE_SPEED = 900.0
CEIL_R, B_R = 3000.0, 3800.0
SIDE_GROW = 0.45
SIDE_SOFT = 2
SIDE_GAIN = 0.3
DEEP = np.array([.03, .22, .34], np.float32); MID = np.array([.20, .62, .74], np.float32); LIGHT = np.array([.72, .95, 1.0], np.float32)


def noise(r, h, w, beta, lo, hi):
    fy = np.fft.fftfreq(h)[:, None] * h; fx = np.fft.rfftfreq(w)[None, :] * h
    f = np.hypot(fx, fy); f[0, 0] = 1
    sp = (r.standard_normal(f.shape) + 1j * r.standard_normal(f.shape)) * f ** -beta
    sp *= (1 - np.exp(-(f / lo) ** 2)) * np.exp(-(f / hi) ** 2); sp[0, 0] = 0
    n = np.fft.irfft2(sp, s=(h, w))
    a, b = np.percentile(n, [1, 99])
    return np.clip((n - a) / (b - a), 0, 1).astype(np.float32)


def puff(seed, h=448, w=768):
    """One procedural soft nebula puff on black (premultiplied RGB), irregular outline, wispy inside."""
    r = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    big = noise(r, h, w, 2.2, 1.2, 7); wx = noise(r, h, w, 2.0, 2, 10) - .5; wy = noise(r, h, w, 2.0, 2, 10) - .5
    fil = noise(r, h, w, 1.9, 2.5, 14); fine = noise(r, h, w, 1.7, 6, 60)
    mx, my = xx + 90 * wx, yy + 90 * wy
    fil = cv2.remap(fil, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    fine = cv2.remap(fine, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    rad = np.hypot((xx - w / 2) / (w * .40), (yy - h / 2) / (h * .36)) + .55 * (big - .5) + .25 * wx
    env = ss(1.0, .25, rad)
    # soft billows, no thin ridge lines (those read as artificial 'fingerprints' when a puff is close)
    bil = ss(.25, .85, .6 * fil + .4 * fine)
    d = env * (.18 + .95 * bil) * ss(.2, .7, big * .6 + env * .6)
    d = cv2.GaussianBlur(np.clip(d, 0, 1.2), (0, 0), 2.5)[..., None]
    col = DEEP + (MID - DEEP) * ss(0, .45, d) + (LIGHT - MID) * ss(.5, 1.1, d)
    return (col * np.clip(d * 1.15, 0, 1)).astype(np.float32)


def mips(im):
    pyr = [im]
    while pyr[-1].shape[1] > 48: pyr.append(cv2.pyrDown(pyr[-1]))
    return pyr


class Clouds:
    def __init__(self, frame_dirs, tex):
        self.src = []
        for d in frame_dirs:                                   # video sources
            fs = sorted(glob.glob(os.path.join(d, "*.png")))
            a, b = cv2.imread(fs[0]).astype(np.float32), cv2.imread(fs[-1]).astype(np.float32)
            if np.abs(a - b).mean() < 3: fs = fs[:-1]          # last frame repeats the first
            npy = d.rstrip("/") + f"_tex{tex}.npy"          # decoded once, then memory-mapped (shared between jobs)
            if not os.path.exists(npy):
                F = []
                for f in fs:
                    im = cv2.cvtColor(cv2.imread(f), cv2.COLOR_BGR2RGB)
                    if tex != 1.0: im = cv2.resize(im, None, fx=tex, fy=tex, interpolation=cv2.INTER_AREA)
                    F.append(im)
                np.save(npy + ".tmp.npy", np.stack(F)); os.replace(npy + ".tmp.npy", npy)
            F = np.load(npy, mmap_mode="r")
            h, w = F[0].shape[:2]
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            self.src.append(dict(F=F, n=len(F), w=w, h=h,
                                 feather=ss(2, 40 * tex + 4, np.minimum.reduce([xx, w - 1 - xx, yy, h - 1 - yy]))[..., None]))
        self.nvid = len(self.src)
        for k in range(6):                                     # procedural sources
            p = puff(500 + k)
            self.src.append(dict(pyr=mips(p), w=p.shape[1], h=p.shape[0]))
        r = np.random.default_rng(11)
        self.C = []

        def add(z0, u, v, R, s, vid):
            # the distance at which it sits where (u, v) says: near ones fill the outer screen late, far ones early.
            # Far-placed clouds are made bigger, so the distance is never empty.
            Dref = min(z0, r.uniform(9000.0, 30000.0))
            R = R * float(np.clip(Dref / 14000.0, .85, 1.9))
            x, y = u * A_HALF[0] * Dref, v * A_HALF[1] * Dref
            m = np.hypot(x / 2600, y / 1500)                   # keep a clear lane down the middle
            if m < 1: x, y = x / max(m, .2), y / max(m, .2)
            z0 = z0 + V * LEAD
            c = dict(x=float(x), y=float(y), z0=float(z0), R=float(R), src=s, vid=vid,
                     toff=float(r.integers(3)) * 8 / 3 if vid else 0.0, mirror=bool(r.integers(2)),
                     roll0=r.uniform(-.6, .6) if vid else r.uniform(0, 6.28),
                     roll=np.radians(r.uniform(.3, .9)) * (1 if r.integers(2) else -1), sroll=r.uniform(-.35, .35),
                     gain=r.uniform(.8, 1.0))
            ex_top = y / A_HALF[1] if y > 0 else -1; ex_left = -x / A_HALF[0] if x < 0 else -1
            ex_other = max(-y / A_HALF[1], x / A_HALF[0])
            c["t_ceil"] = (z0 - ex_top) / V if ex_top >= max(ex_left, ex_other) else None       # leaves through the top first
            c["t_b"] = (z0 - ex_left) / V if ex_left >= max(ex_top, ex_other) else None         # leaves through the left first
            c["cross_c"] = float(np.clip(x / 4500 * 380, -420, 420)); c["cross_b"] = float(np.clip(y / 2500 * 200, -230, 230))
            self.C.append(c)

        zs = np.sort(r.uniform(7000, LAST_Z + 12000, N_VIDEO))
        for k, z0 in enumerate(zs):                            # video clouds: main area (two of them far out)
            outer = k in (4, 10)
            u, v = (r.uniform(-1.25, 1.25), r.uniform(-1.3, 1.3)) if outer else (r.uniform(-.72, .72), r.uniform(-.8, .8))
            add(z0, u, v, r.uniform(3300, 4500), k % self.nvid, True)
        for k, z0 in enumerate(np.sort(r.uniform(5000, LAST_Z + 16000, N_PROC))):
            while True:                                        # procedural puffs: outer areas of the view
                u, v = r.uniform(-1.35, 1.35), r.uniform(-1.5, 1.5)
                if max(abs(u) / .62, abs(v) / .7) > 1: break
            add(z0, u, v, r.uniform(2600, 5200), self.nvid + k % 6, False)
        self.C.sort(key=lambda q: -q["z0"])
        self._cache = {}
        print(f"{self.nvid} clips, {len(self.C)} clouds", flush=True)

    def pyr(self, c, t):
        s = self.src[c["src"]]
        if not c["vid"]: return s["pyr"]
        p = ((t + c["toff"]) * SRC_FPS * RATE) % s["n"]
        key = (c["src"], round(p, 4))
        if key not in self._cache:
            i = int(p); f = p - i
            im = (s["F"][i].astype(np.float32) * (1 - f) + s["F"][(i + 1) % s["n"]].astype(np.float32) * f) / 255.0
            im = np.clip((im - 2 / 255) / (1 - 2 / 255), 0, 1) * s["feather"]
            if len(self._cache) > 8: self._cache.clear()
            self._cache[key] = mips(im)
        return self._cache[key]

    def _draw(self, rgb, Sf, c, t, smp, k, soft):
        s = self.src[c["src"]]; half = s["w"] / 2.0
        cx, cy, unit, _ = smp[len(smp) // 2]
        rr = 1.25 * half / unit
        if cx + rr < Sf["lo"][0] or cx - rr > Sf["hi"][0] or cy + rr < Sf["lo"][1] or cy - rr > Sf["hi"][1]: return
        g = 8
        sub = (Sf["X"][::g, ::g] - cx) ** 2 + (Sf["Y"][::g, ::g] - cy) ** 2 < rr * rr
        if not sub.any(): return
        rows = np.nonzero(sub.any(1))[0]; cols = np.nonzero(sub.any(0))[0]
        r0, r1 = max(0, rows[0] * g - g), min(Sf["H"], rows[-1] * g + 2 * g)
        c0, c1 = max(0, cols[0] * g - g), min(Sf["W"], cols[-1] * g + 2 * g)
        # soft things (procedural puffs, the mist on the ceiling / house left) are drawn at half resolution on masters
        st = 2 if (max(Sf["W"], Sf["H"]) >= 2000 and (soft or not c["vid"])) else 1
        if st == 2: r1 -= (r1 - r0) % 2; c1 -= (c1 - c0) % 2
        if r1 - r0 < 2 or c1 - c0 < 2: return
        pyr = self.pyr(c, t)
        lv = int(np.clip(np.floor(np.log2(max(unit * Sf["dp"] * st, 1e-3)) + .25), 0, len(pyr) - 1))
        if soft: lv = min(lv + (soft if c["vid"] else 1), len(pyr) - 1)
        tex = pyr[lv]; f = 2.0 ** -lv
        # every surface's (X, Y) is affine in its pixel grid, so each sample is one warpAffine (no per-pixel maps)
        if "aff" not in Sf:
            X, Y = Sf["X"], Sf["Y"]
            Sf["aff"] = (float(X[0, 0]), float(X[0, 1] - X[0, 0]), float(X[1, 0] - X[0, 0]),
                         float(Y[0, 0]), float(Y[0, 1] - Y[0, 0]), float(Y[1, 0] - Y[0, 0]))
        X0, Xi, Xj, Y0, Yi, Yj = Sf["aff"]
        o0 = (st - 1) / 2.0                                    # centre of each half-res cell
        Xb = X0 + Xi * (c0 + o0) + Xj * (r0 + o0); Yb = Y0 + Yi * (c0 + o0) + Yj * (r0 + o0)
        size = ((c1 - c0) // st, (r1 - r0) // st)
        inter = cv2.INTER_CUBIC if (c["vid"] and st == 1 and unit * Sf["dp"] < 1) else cv2.INTER_LINEAR
        m = -1.0 if c["mirror"] else 1.0
        acc = None
        for (sx, sy, un, ang) in smp:
            ca, sa = float(np.cos(ang)), float(np.sin(ang))
            ax, ay = f * m * un * ca, f * m * un * sa          # src_x = ax*X + ay*Y + a0
            a0 = f * s["w"] / 2 - .5 * (1 - f) - ax * sx - ay * sy
            bx, by = f * un * sa, -f * un * ca                 # src_y = bx*X + by*Y + b0
            b0 = f * s["h"] / 2 - .5 * (1 - f) - bx * sx - by * sy
            M = np.array([[(ax * Xi + ay * Yi) * st, (ax * Xj + ay * Yj) * st, ax * Xb + ay * Yb + a0],
                          [(bx * Xi + by * Yi) * st, (bx * Xj + by * Yj) * st, bx * Xb + by * Yb + b0]], np.float64)
            o = cv2.warpAffine(tex, M, size, flags=inter | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            acc = o if acc is None else cv2.add(acc, o)
        if st == 2: acc = cv2.resize(acc, (c1 - c0, r1 - r0), interpolation=cv2.INTER_LINEAR)
        # clouds combine like light (screen): reg = 1 - (1 - reg) * (1 - acc*k), done in place
        acc *= -(k / len(smp)); acc += 1.0; np.clip(acc, 0, 1, out=acc)
        reg = rgb[r0:r1, c0:c1]
        reg -= 1.0; reg *= acc; reg += 1.0

    def render(self, Sf, t, shutter):
        rgb = np.zeros((Sf["H"], Sf["W"], 3), np.float32)
        fade = float(ss(0, FADE_IN, t)) * float(ss(CLIP_S, CLIP_S - FADE_OUT, t))
        if fade <= 0: return rgb
        isA = Sf["name"] == "A"; isB = Sf["name"] == "B"
        for c in self.C:
            s = self.src[c["src"]]; half = s["w"] / 2.0
            g0 = (GAIN if c["vid"] else PROC_GAIN) * c["gain"]
            if isA:
                D = c["z0"] - V * t
                if D < 60 or D > D_FAR: continue
                D1 = max(D - V * shutter, 1.0)
                move = (np.hypot(c["x"], c["y"]) + c["R"]) * abs(1 / D1 - 1 / D) / Sf["dp"]
                ns = int(np.clip(np.ceil(move / (1.5 if c["vid"] else 4.0)), 1, 6 if c["vid"] else 3))
                smp = []
                for j in range(ns):
                    tt = t + shutter * (j + .5) / ns
                    Dj = max(c["z0"] - V * tt, 1.0)
                    smp.append((c["x"] / Dj, c["y"] / Dj, half / c["R"] * Dj, c["roll0"] + c["roll"] * tt))
                k = g0 * fade * float(ss(D_FAR, .62 * D_FAR, D)) * float(ss(300, 3300, D)) * (.6 + .4 * float(ss(.8 * D_FAR, .25 * D_FAR, D)))
                self._draw(rgb, Sf, c, t, smp, k, 0)
            else:
                t0 = c["t_b"] if isB else c["t_ceil"]
                if t0 is None: continue
                base = (B_R if isB else CEIL_R) * c["R"] / 4000.0
                if t < t0 - 1 or SIDE_SPEED * (t - t0) > 2.2 * base + C_L + 4000: continue
                smp = []
                for j in range(2):
                    tt = t + shutter * (j + .5) / 2
                    sa_ = SIDE_SPEED * (tt - t0) - 0.55 * base
                    Rpx = base * (1 + SIDE_GROW * np.clip((tt - t0) * SIDE_SPEED / (C_L + base), 0, 1.5))
                    smp.append((c["cross_b"] if isB else c["cross_c"], sa_, half / Rpx, np.pi / 2 + c["sroll"] + c["roll"] * tt))
                self._draw(rgb, Sf, c, t, smp, SIDE_GAIN * g0 / GAIN * fade, SIDE_SOFT)
        return rgb


if __name__ == "__main__":
    args = sys.argv[1:]
    OUTF, SURF = args[0], args[1]
    FL = args[2:]
    has = lambda k: any(f.startswith(k + "=") for f in FL)
    opt = lambda k, d: type(d)([f.split("=", 1)[1] for f in FL if f.startswith(k + "=")][0]) if has(k) else d
    TEST = "test" in FL
    DIRS = opt("frames", "").split(",")

    if SURF == "allscreens":
        C = Clouds(DIRS, opt("tex", 0.5))
        FPS = 30
        dims = [(1280, 512), (1280, 202), (1280, 256)]
        SS = [surface(n, w, h) for n, (w, h) in zip(("A", "B", "CEIL"), dims)]
        rd = [subprocess.Popen(["ffmpeg", "-loglevel", "error", "-stream_loop", "-1", "-i", p, "-f", "rawvideo",
                                "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE) for p in FL[:3]]
        GAP = 14
        HT = sum(h for _, h in dims) + 2 * GAP
        LO, HI = opt("lo", 0), opt("hi", 0) or int(CLIP_S * FPS)
        times = [float(x) for x in opt("times", "").split(",")] if TEST else None
        e = None if TEST else enc264(1280, HT, FPS, OUTF + ".tmp.mp4")
        for n in range(HI):
            t = n / FPS
            want = n >= LO and ((not TEST) or any(abs(t - x) < .5 / FPS for x in times))
            tiles = []
            for S_, r_, (w, h) in zip(SS, rd, dims):
                bg = np.frombuffer(r_.stdout.read(w * h * 3), np.uint8).reshape(h, w, 3)
                if want: tiles.append(u8(1 - (1 - bg.astype(np.float32) / 255) * (1 - tone(C.render(S_, t, .5 / FPS)))))
            if not want:
                if TEST and t > max(times): break
                continue
            fr = np.zeros((HT, 1280, 3), np.uint8); y = 0
            for tl in tiles:
                fr[y:y + tl.shape[0]] = tl; y += tl.shape[0] + GAP
            if TEST: cv2.imwrite(OUTF.replace(".mp4", f"_{t:05.2f}s.png"), cv2.cvtColor(fr, cv2.COLOR_RGB2BGR))
            else: e.stdin.write(fr.tobytes())
        for r_ in rd: r_.kill()
        if e:
            e.stdin.close(); assert e.wait() == 0
            os.rename(OUTF + ".tmp.mp4", OUTF)
        print("DONE"); sys.exit()

    W, H = int(FL[0]), int(FL[1])
    FPS = opt("fps", 60)
    C = Clouds(DIRS, opt("tex", 1.0))
    LO, HI = opt("lo", 0), opt("hi", 0) or int(round(CLIP_S * FPS))
    S_ = surface("CEILPHYS" if SURF == "CEILMAP" else SURF, W, H)
    tmp = OUTF + ".tmp.mp4"
    if "preview" in FL:
        e = enc264(W, H, FPS, tmp)
        for n in range(LO, HI): e.stdin.write(u8(tone(C.render(S_, n / FPS, .5 / FPS))).tobytes())
    else:
        from enc10 import hevc10, dither10, to16
        if SURF == "CEILMAP":
            from ceiling_map import pack, CW, CH
            assert (W, H) == (960, 4800)
            e = hevc10(CW, CH, FPS, tmp, opt("maxrate", 0))
        else:
            e = hevc10(W, H, FPS, tmp, opt("maxrate", 0))
        D = dither10(H, W)
        for n in range(LO, HI):
            rgb = C.render(S_, n / FPS, .5 / FPS)
            fr = np.clip(tone(rgb) + D * (rgb.max(2, keepdims=True) > 0), 0, 1)
            if SURF == "CEILMAP": fr = pack(fr)
            e.stdin.write(to16(fr).tobytes())
    e.stdin.close(); assert e.wait() == 0
    os.rename(tmp, OUTF); print("DONE")
