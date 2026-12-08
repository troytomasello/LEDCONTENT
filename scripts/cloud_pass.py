"""Morphing ice cloud pass-by: Easter-egg OVERLAY (cloud on black, for a Screen/Add layer).
Troy's looping AI clip of a teal ice cloud on black (locked camera, gently morphing) becomes one cloud that emerges
as a speck ahead and to the left, grows in true perspective with the star flow, sweeps past the ship on the left,
then drifts along the ceiling and house left (same model as ice_field.py: undistorted cloud at a steady pace,
starting when its centre leaves the main screen; house left lines up with 1/8 down the ceiling).
The cloud keeps morphing the whole time (source clip looped, frames blended in time).

usage: cloud_pass.py OUT.mp4 SURFACE W H frames=DIR [fps=60] [preview] [lo= hi=] [tex=1.0]
       cloud_pass.py OUT.mp4 allscreens BG_A BG_B BG_CEIL frames=DIR [tex=0.5] [lo= hi=] [test times=..]
SURFACE = A | B | CEIL | CEILMAP (give 960 4800).  frames=DIR holds the clip as numbered PNGs.
"""
import os, sys, glob, subprocess, numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ice_field import ss, flight, flight_inv, surface, tone, u8, enc264, A_HALF, C_L, SIDE_SPEED

CLIP_S = 30.0
FADE_IN, FADE_OUT = 2.5, 2.0
T_PASS = 21.0            # when the cloud's plane reaches the viewer
V = 3000.0
POS = (-4300.0, 950.0)   # cloud centre, world units from the flight path: to the left and a little above
R = 4300.0               # world half-width of the source frame (the cloud itself is about 0.78 of that)
ROLL = np.radians(0.6)   # slow roll, rad/s
SRC_FPS = 24.0
RATE = 1.0               # morph speed relative to the source clip
GAIN = 0.85
CEIL_R, B_R = 1150.0, 1500.0     # half-width (px) of the source frame on the ceiling / house left
CEIL_CROSS, B_CROSS = -150.0, 40.0


class Cloud:
    def __init__(self, frames_dir, tex):
        fs = sorted(glob.glob(os.path.join(frames_dir, "*.png")))
        a, b = cv2.imread(fs[0]).astype(np.float32), cv2.imread(fs[-1]).astype(np.float32)
        if np.abs(a - b).mean() < 3: fs = fs[:-1]            # last frame repeats the first: drop it for a clean cycle
        self.F = []
        for f in fs:
            im = cv2.cvtColor(cv2.imread(f), cv2.COLOR_BGR2RGB)
            if tex != 1.0: im = cv2.resize(im, None, fx=tex, fy=tex, interpolation=cv2.INTER_AREA)
            self.F.append(im)
        self.n = len(self.F)
        h, w = self.F[0].shape[:2]
        self.half, self.cx, self.cy = w / 2.0, w / 2.0, h / 2.0
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        self.feather = ss(2, 40 * tex + 4, np.minimum.reduce([xx, w - 1 - xx, yy, h - 1 - yy]))[..., None]
        self.t_exit = T_PASS - flight_inv(-POS[0] / A_HALF[0] / V)    # centre leaves A's left edge
        print(f"{self.n} frames {w}x{h}; leaves the main screen at {self.t_exit:.1f} s", flush=True)

    def frame(self, t):
        """Source clip at time t (looped, linear blend between frames), premultiplied float RGB + mips."""
        p = (t * SRC_FPS * RATE) % self.n
        i = int(p); f = p - i
        im = (self.F[i].astype(np.float32) * (1 - f) + self.F[(i + 1) % self.n].astype(np.float32) * f) / 255.0
        im = np.clip((im - 2 / 255) / (1 - 2 / 255), 0, 1) * self.feather
        pyr = [im]
        while pyr[-1].shape[1] > 48: pyr.append(cv2.pyrDown(pyr[-1]))
        return pyr

    def depth(self, t):
        return V * flight(T_PASS - t)

    def render(self, Sf, t, shutter):
        H, W = Sf["H"], Sf["W"]
        rgb = np.zeros((H, W, 3), np.float32)
        fade = float(ss(0, FADE_IN, t)) * float(ss(CLIP_S, CLIP_S - FADE_OUT, t))
        if fade <= 0: return rgb
        if Sf["name"] == "A":
            D = self.depth(t)
            if D < 60: return rgb
            D1 = max(self.depth(t + shutter), 1.0)
            move = (abs(POS[0]) + R) * abs(1 / D1 - 1 / D) / Sf["dp"]
            ns = int(np.clip(np.ceil(move / 1.5), 1, 8))
            smp = []
            for j in range(ns):
                tt = t + shutter * (j + .5) / ns
                Dj = max(self.depth(tt), 1.0)
                smp.append((POS[0] / Dj, POS[1] / Dj, self.half / R * Dj, ROLL * tt))
            k = fade * float(ss(0, 500, D))
        else:
            isB = Sf["name"] == "B"
            smp = []
            for j in range(2):
                tt = t + shutter * (j + .5) / 2
                s = SIDE_SPEED * (tt - self.t_exit)
                Rpx = B_R if isB else CEIL_R
                # house left: frame x runs along the window; ceiling: frame x runs along the strip
                smp.append((B_CROSS if isB else CEIL_CROSS, s, self.half / Rpx, np.pi / 2 if True else 0))
            k = fade
        cx, cy, unit, _ = smp[len(smp) // 2]
        rr = 1.25 * self.half / unit
        if cx + rr < Sf["lo"][0] or cx - rr > Sf["hi"][0] or cy + rr < Sf["lo"][1] or cy - rr > Sf["hi"][1]: return rgb
        g = 8
        sub = (Sf["X"][::g, ::g] - cx) ** 2 + (Sf["Y"][::g, ::g] - cy) ** 2 < rr * rr
        if not sub.any(): return rgb
        rows = np.nonzero(sub.any(1))[0]; cols = np.nonzero(sub.any(0))[0]
        r0, r1 = max(0, rows[0] * g - g), min(H, rows[-1] * g + 2 * g)
        c0, c1 = max(0, cols[0] * g - g), min(W, cols[-1] * g + 2 * g)
        Xw, Yw = Sf["X"][r0:r1, c0:c1], Sf["Y"][r0:r1, c0:c1]
        pyr = self.frame(t)
        lv = int(np.clip(np.floor(np.log2(max(unit * Sf["dp"], 1e-3)) + .25), 0, len(pyr) - 1))
        tex = pyr[lv]; f = 2.0 ** -lv
        acc = None
        for (sx, sy, un, ang) in smp:
            ca, sa = float(np.cos(ang)), float(np.sin(ang))
            wx = (Xw - sx) * un; wy = (Yw - sy) * un
            lx = wx * ca + wy * sa; ly = wy * ca - wx * sa
            o = cv2.remap(tex, ((self.cx + lx) * f).astype(np.float32), ((self.cy - ly) * f).astype(np.float32),
                          cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            acc = o if acc is None else acc + o
        rgb[r0:r1, c0:c1] = acc * (GAIN * k / len(smp))
        return rgb


if __name__ == "__main__":
    args = sys.argv[1:]
    OUTF, SURF = args[0], args[1]
    FL = args[2:]
    has = lambda k: any(f.startswith(k + "=") for f in FL)
    opt = lambda k, d: type(d)([f.split("=", 1)[1] for f in FL if f.startswith(k + "=")][0]) if has(k) else d
    TEST = "test" in FL

    if SURF == "allscreens":
        C = Cloud(opt("frames", ""), opt("tex", 0.5))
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
    C = Cloud(opt("frames", ""), opt("tex", 1.0))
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
