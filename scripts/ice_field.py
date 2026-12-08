"""Ice nebula field fly-through (v02): Easter-egg OVERLAY (cloud on black, for a Screen/Add layer).
A field of ice-nebula TUNNELS emerges from a speck and spreads out as we fly forward. Every tunnel is a stack of
Troy's Nano Banana ice images in depth (like the nebula ring tunnel), so its layers stream past one after another.
Four big tunnels pass close around us (above-left, above-right, below-right, below-left); we fly between them, not
through the middle one, which stays ahead in the distance until the clip fades out.

Main screen (A): true perspective from one viewer. Ceiling and house left: NOT a perspective window (off-axis
clouds seen at that angle smear into streaks). Instead every layer that leaves A's top edge (ceiling) or left edge
(house left) drifts along that surface as an undistorted cloud at a steady pace, upstage -> downstage / right -> left,
starting the moment its centre leaves A. House left's upstage end lines up with 1/8 down the ceiling.

usage: ice_field.py OUT.mp4 SURFACE W H images=a,b,c [fps=60] [preview] [lo= hi=]
       ice_field.py OUT.mp4 allscreens BG_A BG_B BG_CEIL images=a,b,c [lo= hi=] [test times=..]
SURFACE = A | B | CEIL (physical strip, DJ end on the left) | CEILMAP (packed 2160x3840 master, give 960 4800)
"""
import os, sys, subprocess, numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# ---------------- timing ---------------------------------------------------------------------------------
CLIP_S = 44.0
FADE_IN = 2.5
FADE_OUT = 3.0
T_PASS = 26.0            # when the first layer of the first close tunnel reaches the viewer
V = 3000.0               # world units (A pixels at the screen plane) per second of flight
KEEP, KZ = 8.0, 3.0      # true speed for the last KEEP s before T_PASS, exponential (constant zoom rate) before that
# ---------------- tunnels --------------------------------------------------------------------------------
NLAYER = 6               # images stacked in each tunnel
SPACING = 0.9 * V        # distance between layers (0.9 s of flight)
HOLE = (0.10, 0.34)      # tunnel mouth: fully open inside 0.10, full cloud beyond 0.34 (fractions of the image half-width)
# ---------------- room -----------------------------------------------------------------------------------
VIEW = 6000.0
A_W, A_H = 3840.0, 1536.0
B_W, B_H = 3648.0, 576.0
C_L, C_W = 4800.0, 960.0
B_START = 1 / 8          # house left's upstage end lines up with 1/8 down the ceiling
SIDE_SPEED = 520.0       # px/s along the ceiling and house left (about 9 s to cross the ceiling, as in the ring v04)
CEIL_R, B_R = 540.0, 470.0   # half-size (px) of a 2700-unit image on the ceiling / house left
IMG_GAIN = 0.62
A_HALF = (A_W / 2 / VIEW, A_H / 2 / VIEW)

IMAGES = [a.split("=", 1)[1].split(",") for a in sys.argv if a.startswith("images=")]
IMAGES = IMAGES[0] if IMAGES else []


def ss(a, b, x):
    t = np.clip((np.asarray(x, np.float32) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def flight(r):
    return r if r <= KEEP else KEEP + KZ * (np.exp((r - KEEP) / KZ) - 1)


def flight_inv(F):
    return F if F <= KEEP else KEEP + KZ * np.log((F - KEEP) / KZ + 1)


def cam_z(t):
    return -V * flight(T_PASS - t)


def load_sprite(path):
    """Image on black -> RGBA mip pyramid (premultiplied), pivot = the tunnel hole, half = half the image width."""
    im = cv2.cvtColor(cv2.imread(path), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
    H, W = im.shape[:2]
    im = np.clip((im - 2 / 255) / (1 - 2 / 255), 0, 1)
    Ls = cv2.GaussianBlur(im.max(2), (0, 0), 25)
    y0, y1, x0, x1 = int(H * .3), int(H * .7), int(W * .38), int(W * .62)
    j, i = np.unravel_index(np.argmin(Ls[y0:y1, x0:x1]), (y1 - y0, x1 - x0))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    im *= ss(4, 110, np.minimum.reduce([xx, W - 1 - xx, yy, H - 1 - yy]))[..., None]   # feather the frame edge
    # open the small hole into a real tunnel mouth, so stacked layers show the ones behind through it
    im *= ss(HOLE[0] * W / 2, HOLE[1] * W / 2, np.hypot(xx - (x0 + i), yy - (y0 + j)))[..., None]
    a = 1 - np.exp(-2.2 * im.max(2, keepdims=True))
    pyr = [np.concatenate([im, a], 2).astype(np.float32)]
    while pyr[-1].shape[1] > 24:
        pyr.append(cv2.pyrDown(pyr[-1]))
    return dict(pyr=pyr, hx=float(x0 + i), hy=float(y0 + j), half=W / 2.0)


def build_field(nimg):
    """Tunnels (x, y, z of the first layer, half-size R), then every tunnel expanded into NLAYER sprites."""
    r = np.random.default_rng(7)
    T = []
    for sx, sy, dt in [(-1, 1, 0.0), (1, 1, 0.8), (1, -1, 1.6), (-1, -1, 2.4)]:       # the four we fly between
        T.append(dict(x=sx * 3000 + r.uniform(-250, 250), y=sy * 1700 + r.uniform(-150, 150), z=V * dt,
                      R=2700 * r.uniform(.92, 1.08)))
    T.append(dict(x=0.0, y=0.0, z=V * 26, R=3600))                                    # the middle one: never reached
    placed = []
    while len(placed) < 9:                                                            # the rest of the field
        ang = r.uniform(0, 2 * np.pi); rad = r.uniform(4800, 15000)
        x, y, z = rad * np.cos(ang), rad * np.sin(ang) * .7, V * r.uniform(-7, 22)
        if all(np.hypot(x / (z + 9e4) - a / (c + 9e4), y / (z + 9e4) - b / (c + 9e4)) > .05 for a, b, c in placed):
            placed.append((x, y, z))
    T += [dict(x=x, y=y, z=z, R=r.uniform(1800, 3800)) for x, y, z in placed]
    S = []
    for k, tn in enumerate(T):
        dirn = 1 if r.integers(2) else -1                    # a tunnel's layers all turn the same way
        for j in range(NLAYER):
            R = tn["R"] * r.uniform(.88, 1.1)
            S.append(dict(tx=tn["x"], ty=tn["y"], tR=tn["R"], layer=j,
                          x=tn["x"] + r.uniform(-.015, .015) * tn["R"], y=tn["y"] + r.uniform(-.015, .015) * tn["R"],
                          z=tn["z"] + j * SPACING * r.uniform(.85, 1.15), R=R, img=(k + j) % nimg,
                          mirror=bool(r.integers(2)), rot0=r.uniform(0, 2 * np.pi),
                          spin=np.radians(r.uniform(1.3, 2.8)) * dirn, gain=r.uniform(.85, 1.0) * (1 - .08 * j),
                          jc=r.uniform(-.08, .08)))
    for s_ in S:      # when the layer's centre leaves A through the top edge (-> ceiling) / left edge (-> house left)
        s_["t_ceil"] = T_PASS - flight_inv((s_["ty"] / A_HALF[1] - s_["z"]) / V) if s_["ty"] > 0 and s_["ty"] / A_HALF[1] > s_["z"] else None
        s_["t_b"] = T_PASS - flight_inv((-s_["tx"] / A_HALF[0] - s_["z"]) / V) if s_["tx"] < 0 and -s_["tx"] / A_HALF[0] > s_["z"] else None
    return S


def surface(name, W, H):
    """Per-pixel coordinates. A: viewing direction (x, y)/depth. Sides: (cross, along) in physical px."""
    jj, ii = np.mgrid[0:H, 0:W].astype(np.float32)
    u, v = (ii + .5) / W, (jj + .5) / H
    if name == "A":
        X = (u - .5) * A_W / VIEW; Y = (.5 - v) * A_H / VIEW; dp = A_W / VIEW / W
    elif name == "B":
        X = (.5 - v) * B_H; Y = B_START * C_L + (1 - u) * B_W; dp = B_W / W        # right end = upstage
    else:
        along, across = (u, v) if name == "CEIL" else (v, u)
        X = (across - .5) * C_W; Y = along * C_L; dp = C_L / (W if name == "CEIL" else H)
    return dict(name=name, W=W, H=H, X=np.ascontiguousarray(X), Y=np.ascontiguousarray(Y), dp=float(dp),
                lo=(float(X.min()), float(Y.min())), hi=(float(X.max()), float(Y.max())))


class Field:
    def __init__(self):
        assert IMAGES, "images=... required"
        self.img = [load_sprite(p) for p in IMAGES]
        self.S = build_field(len(self.img))

    def _draw(self, rgb, alpha, Sf, im, s_, samples, k):
        """samples: [(cx, cy, unit, ang)], unit = image px per coordinate unit. Composites the averaged sprite."""
        cx, cy, unit, _ = samples[len(samples) // 2]
        rr = 1.45 * im["half"] / unit
        if cx + rr < Sf["lo"][0] or cx - rr > Sf["hi"][0] or cy + rr < Sf["lo"][1] or cy - rr > Sf["hi"][1]: return
        g = 8
        sub = (Sf["X"][::g, ::g] - cx) ** 2 + (Sf["Y"][::g, ::g] - cy) ** 2 < rr * rr
        if not sub.any(): return
        rows = np.nonzero(sub.any(1))[0]; cols = np.nonzero(sub.any(0))[0]
        r0, r1 = max(0, rows[0] * g - g), min(Sf["H"], rows[-1] * g + 2 * g)
        c0, c1 = max(0, cols[0] * g - g), min(Sf["W"], cols[-1] * g + 2 * g)
        Xw, Yw = Sf["X"][r0:r1, c0:c1], Sf["Y"][r0:r1, c0:c1]
        lv = int(np.clip(np.floor(np.log2(max(unit * Sf["dp"], 1e-3)) + .25), 0, len(im["pyr"]) - 1))
        tex = im["pyr"][lv]; f = 2.0 ** -lv
        acc = None
        for (sx, sy, un, ang) in samples:
            ca, sa = float(np.cos(ang)), float(np.sin(ang))
            wx = (Xw - sx) * un; wy = (Yw - sy) * un
            lx = wx * ca + wy * sa; ly = wy * ca - wx * sa
            if s_["mirror"]: lx = -lx
            smp = cv2.remap(tex, ((im["hx"] + lx) * f).astype(np.float32), ((im["hy"] - ly) * f).astype(np.float32),
                            cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            acc = smp if acc is None else acc + smp
        acc /= len(samples)
        a = acc[..., 3] * k
        reg = rgb[r0:r1, c0:c1]; reg *= (1 - a[..., None]); reg += acc[..., :3] * (IMG_GAIN * k)
        ra = alpha[r0:r1, c0:c1]; ra *= (1 - a); ra += a

    def render(self, Sf, t, shutter):
        H, W = Sf["H"], Sf["W"]
        rgb = np.zeros((H, W, 3), np.float32); alpha = np.zeros((H, W), np.float32)
        fade = float(ss(0, FADE_IN, t)) * float(ss(CLIP_S, CLIP_S - FADE_OUT, t))
        if fade <= 0: return rgb, alpha
        if Sf["name"] == "A":
            cz = cam_z(t); cz1 = cam_z(t + shutter)
            for s_ in sorted(self.S, key=lambda q: -q["z"]):                     # far to near
                D = s_["z"] - cz
                if D < 60: continue
                im = self.img[s_["img"]]; scale = im["half"] / s_["R"]
                D1 = max(s_["z"] - cz1, 1.0)
                move = (abs(s_["x"]) + 1.45 * s_["R"]) * abs(1 / D1 - 1 / D) / Sf["dp"]
                ns = int(np.clip(np.ceil(move / 1.5), 1, 8))
                smp = []
                for j in range(ns):
                    tt = t + shutter * (j + .5) / ns
                    Dj = max(s_["z"] - cam_z(tt), 1.0)
                    smp.append((s_["x"] / Dj, s_["y"] / Dj, scale * Dj, s_["rot0"] + s_["spin"] * tt))
                depth = .6 + .4 * float(ss(11 * V, 2 * V, D))                    # far layers dimmer: reads as depth
                self._draw(rgb, alpha, Sf, im, s_, smp, fade * s_["gain"] * depth * float(ss(0, 400, D)))
            return rgb, alpha
        # ceiling / house left: undistorted clouds drifting along the surface
        isB = Sf["name"] == "B"
        key = "t_b" if isB else "t_ceil"
        for s_ in sorted((q for q in self.S if q[key] is not None), key=lambda q: -q[key]):   # later ones underneath
            im = self.img[s_["img"]]
            base = (B_R if isB else CEIL_R) * s_["R"] / 2700.0
            if isB:
                cross = float(np.clip(s_["ty"] / -s_["tx"] * (A_W / 2) / (A_H / 2), -1, 1)) * .2 * B_H
            else:
                cross = float(np.clip(s_["tx"] / s_["ty"] * (A_H / 2) * .25, -330, 330))
            cross += s_["jc"] * base
            smp = []
            for j in range(2):
                tt = t + shutter * (j + .5) / 2
                s = SIDE_SPEED * (tt - s_[key])
                Rpx = base * (1 + .3 * np.clip(s / C_L, 0, 1))
                smp.append((cross, s, im["half"] / Rpx, s_["rot0"] + s_["spin"] * tt))
            self._draw(rgb, alpha, Sf, im, s_, smp, fade * s_["gain"])
        return rgb, alpha


def tone(x):
    return np.where(x < .6, x, .6 + .3 * (1 - np.exp(-(x - .6) / .3))).astype(np.float32)


def u8(x):
    return np.ascontiguousarray((np.clip(x, 0, 1) * 255 + .5).astype(np.uint8))


def enc264(w, h, fps, path):
    return subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
                             "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "22",
                             "-pix_fmt", "yuv420p", "-movflags", "+faststart", path], stdin=subprocess.PIPE)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("images=")]
    OUTF, SURF = args[0], args[1]
    FL = args[2:]
    has = lambda k: any(f.startswith(k + "=") for f in FL)
    opt = lambda k, d: type(d)([f.split("=", 1)[1] for f in FL if f.startswith(k + "=")][0]) if has(k) else d
    TEST = "test" in FL
    FLD = Field()

    if SURF == "allscreens":
        FPS = 30
        dims = [(1280, 512), (1280, 202), (1280, 256)]
        SS = [surface(n, w, h) for n, (w, h) in zip(("A", "B", "CEIL"), dims)]
        rd = [subprocess.Popen(["ffmpeg", "-loglevel", "error", "-stream_loop", "-1", "-i", p, "-f", "rawvideo",
                                "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE) for p in FL[:3]]
        GAP = 14
        HT = sum(h for _, h in dims) + 2 * GAP
        N = int(CLIP_S * FPS)
        LO, HI = opt("lo", 0), opt("hi", 0) or N
        times = [float(x) for x in opt("times", "").split(",")] if TEST else None
        e = None if TEST else enc264(1280, HT, FPS, OUTF + ".tmp.mp4")
        for n in range(HI):
            t = n / FPS
            want = n >= LO and ((not TEST) or any(abs(t - x) < .5 / FPS for x in times))
            tiles = []
            for S_, r_, (w, h) in zip(SS, rd, dims):
                bg = np.frombuffer(r_.stdout.read(w * h * 3), np.uint8).reshape(h, w, 3)
                if not want: continue
                rgb, a = FLD.render(S_, t, .5 / FPS)
                tiles.append(u8(1 - (1 - bg.astype(np.float32) / 255) * (1 - tone(rgb))))
            if not want:
                if TEST and t > max(times): break
                continue
            fr = np.zeros((HT, 1280, 3), np.uint8); y = 0
            for tl in tiles:
                fr[y:y + tl.shape[0]] = tl; y += tl.shape[0] + GAP
            if TEST:
                cv2.imwrite(OUTF.replace(".mp4", f"_{t:05.2f}s.png"), cv2.cvtColor(fr, cv2.COLOR_RGB2BGR))
            else:
                e.stdin.write(fr.tobytes())
        for r_ in rd: r_.kill()
        if e:
            e.stdin.close(); assert e.wait() == 0
            os.rename(OUTF + ".tmp.mp4", OUTF)
        print("DONE"); sys.exit()

    W, H = int(FL[0]), int(FL[1])
    FPS = opt("fps", 60)
    N = int(round(CLIP_S * FPS))
    LO, HI = opt("lo", 0), opt("hi", 0) or N
    S_ = surface("CEILPHYS" if SURF == "CEILMAP" else SURF, W, H)
    tmp = OUTF + ".tmp.mp4"
    if "preview" in FL:
        e = enc264(W, H, FPS, tmp)
        for n in range(LO, HI):
            e.stdin.write(u8(tone(FLD.render(S_, n / FPS, .5 / FPS)[0])).tobytes())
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
            rgb, a = FLD.render(S_, n / FPS, .5 / FPS)
            fr = np.clip(tone(rgb) + D * (rgb.max(2, keepdims=True) > 0), 0, 1)
            if SURF == "CEILMAP": fr = pack(fr)
            e.stdin.write(to16(fr).tobytes())
    e.stdin.close(); assert e.wait() == 0
    os.rename(tmp, OUTF); print("DONE")
