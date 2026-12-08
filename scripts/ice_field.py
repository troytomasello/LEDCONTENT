"""Ice nebula field fly-through: Easter-egg OVERLAY (cloud on black, for a Screen/Add layer).
A field of ice-nebula clusters (Troy's Nano Banana images, each with its own tunnel) emerges from a speck, spreads
out as we fly forward, and four big ones pass close around us: above-left, above-right, below-left, below-right.
We fly between them, not through the middle one, which stays ahead in the distance until the clip fades out.

Same room model as nebula_ring.py (v04): one viewer, one scene, every surface a window; the ceiling and house left
watch each cloud on a slowed clock once it has left the main screen, so the pass along the 60 ft ceiling is unhurried
and house left lines up with 1/8 down the ceiling.

usage: ice_field.py OUT.mp4 SURFACE W H images=a,b,c [fps=60] [preview] [test times=..] [lo= hi=]
       ice_field.py OUT.mp4 allscreens BG_A BG_B BG_CEIL images=a,b,c [tmax=] [test times=..]
SURFACE = A | B | CEIL (physical strip, DJ end on the left) | CEILMAP (packed 2160x3840 master, give 960 4800)
"""
import os, sys, subprocess, numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# ---------------- timing ---------------------------------------------------------------------------------
CLIP_S = 42.0
FADE_IN = 2.5
FADE_OUT = 3.0           # the far middle cluster and any stragglers fade out over the last FADE_OUT s
T_PASS = 27.0            # when the first of the four close clusters reaches the viewer's plane
V = 3000.0               # world units (A pixels at the screen plane) per second of "flight clock"
KEEP, KZ = 8.0, 3.0      # flight clock: true speed for the last KEEP s before T_PASS, exponential (constant zoom) before
# ---------------- room (same assumptions as nebula_ring.py) ---------------------------------------------
VIEW = 6000.0            # viewer distance from A (A pixels)
A_W, A_H = 3840.0, 1536.0
B_W, B_H = 3648.0, 576.0
C_L, C_W = 4800.0, 960.0
CEIL_Y = A_H / 2         # ceiling treated as continuing straight off A's top edge
STRIP_PITCH = 192.0
B_X, B_Y = -2400.0, -250.0
B_START = 1 / 8          # house left's upstage end lines up with 1/8 down the ceiling
SIDE_SLOW = 1.8          # side surfaces: clouds move this much slower once they've left the main screen
SIDE_EASE = 1.2          # s over which that slowdown eases in
IMG_GAIN = 0.62

IMAGES = [a.split("=", 1)[1].split(",") for a in sys.argv if a.startswith("images=")]
IMAGES = IMAGES[0] if IMAGES else []


def ss(a, b, x):
    t = np.clip((np.asarray(x, np.float32) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def flight(r):
    """Distance flown (in seconds of true speed) still to go until T_PASS; exponential before KEEP s out."""
    return r if r <= KEEP else KEEP + KZ * (np.exp((r - KEEP) / KZ) - 1)


def cam_z(t):
    return -V * flight(T_PASS - t)          # camera z; the four close clusters sit near z = 0


# ---------------- sprites -------------------------------------------------------------------------------
def load_sprite(path):
    """Image on black -> RGBA mip pyramid (premultiplied), pivot = the tunnel hole, scale = half the image width."""
    im = cv2.cvtColor(cv2.imread(path), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
    H, W = im.shape[:2]
    im = np.clip((im - 2 / 255) / (1 - 2 / 255), 0, 1)
    L = im.max(2)
    # hole: darkest smoothed spot near the middle
    Ls = cv2.GaussianBlur(L, (0, 0), 25)
    y0, y1, x0, x1 = int(H * .3), int(H * .7), int(W * .38), int(W * .62)
    j, i = np.unravel_index(np.argmin(Ls[y0:y1, x0:x1]), (y1 - y0, x1 - x0))
    hy, hx = y0 + j, x0 + i
    # feather the image border so nothing is ever cut off by the frame edge
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.minimum.reduce([xx, W - 1 - xx, yy, H - 1 - yy])
    im *= ss(4, 110, d)[..., None]
    a = 1 - np.exp(-3.0 * im.max(2, keepdims=True))
    rgba = np.concatenate([im, a], 2).astype(np.float32)
    pyr = [rgba]
    while pyr[-1].shape[1] > 24:
        pyr.append(cv2.pyrDown(pyr[-1]))
    print(f"{os.path.basename(path)}: hole at {hx},{hy}", flush=True)
    return dict(pyr=pyr, hx=float(hx), hy=float(hy), half=W / 2.0, W=W, H=H)


def build_field(nimg):
    """Cluster list: centre (x, y), z, half-size R (world), image, mirror, spin. Fixed seed."""
    r = np.random.default_rng(7)
    S = []
    # the four we fly between: above-left, above-right, below-left, below-right; staggered 0.7 s
    quad = [(-1, 1, 0.0), (1, 1, 0.7), (1, -1, 1.4), (-1, -1, 2.1)]
    for k, (sx, sy, dt) in enumerate(quad):
        S.append(dict(x=sx * 3000 + r.uniform(-250, 250), y=sy * 1700 + r.uniform(-150, 150), z=V * dt,
                      R=2700 * r.uniform(.92, 1.08), img=k % nimg, role="pass"))
    # the middle one, straight ahead and far: never reached
    S.append(dict(x=0.0, y=0.0, z=V * 24, R=3600, img=4 % nimg, role="middle"))
    # the rest of the field: scattered (not a ring), varied sizes, spread in depth; some pass early and far out
    n = 12
    placed = []
    while len(placed) < n:
        ang = r.uniform(0, 2 * np.pi); rad = r.uniform(4800, 15000)
        x, y = rad * np.cos(ang), rad * np.sin(ang) * .7
        z = V * r.uniform(-7, 22)
        # keep apparent neighbours apart: compare directions at a common distance
        if all(np.hypot(x / (z + 9e4) - a / (c + 9e4), y / (z + 9e4) - b / (c + 9e4)) > .045 for a, b, c in placed):
            placed.append((x, y, z))
    for k, (x, y, z) in enumerate(placed):
        S.append(dict(x=x, y=y, z=z, R=r.uniform(1700, 4000), img=(k + 1) % nimg, role="field"))
    for s_ in S:
        s_.update(mirror=bool(r.integers(2)), rot0=r.uniform(0, 2 * np.pi),
                  spin=np.radians(r.uniform(1.3, 2.8)) * (1 if r.integers(2) else -1), gain=r.uniform(.85, 1.0))
    return S


# ---------------- surfaces: per pixel viewing direction p = (x, y) / depth -----------------------------------
def surface(name, W, H):
    jj, ii = np.mgrid[0:H, 0:W].astype(np.float32)
    u, v = (ii + .5) / W, (jj + .5) / H
    if name == "A":
        px = (u - .5) * A_W / VIEW; py = (.5 - v) * A_H / VIEW
        side = False
    else:
        if name == "B":
            zc = B_START * C_L + (1 - u) * B_W        # right end = upstage
            yb = B_Y + (.5 - v) * B_H
            th = np.arctan2(yb, np.full_like(yb, B_X))
            mag = CEIL_Y / (VIEW - zc)                 # B behaves as if it were as close to the axis as the ceiling
        else:
            along, across = (u, v) if name == "CEIL" else (v, u)
            k = np.minimum(np.floor(across * 5), 4)
            xs = (k - 2) * STRIP_PITCH + (across * 5 - k - .5) * (C_W / 5)
            zc = along * C_L
            th = np.arctan2(np.full_like(xs, CEIL_Y), xs)
            mag = np.hypot(xs, CEIL_Y) / (VIEW - zc)
        px, py = mag * np.cos(th), mag * np.sin(th)
        side = True
    # direction change per pixel (for mip selection)
    g = np.hypot(*np.gradient(px)) + np.hypot(*np.gradient(py))
    return dict(name=name, W=W, H=H, px=px.astype(np.float32), py=py.astype(np.float32), side=side,
                dp=float(np.median(g)), pmin=(float(px.min()), float(py.min())), pmax=(float(px.max()), float(py.max())))


A_HALF = (A_W / 2 / VIEW, A_H / 2 / VIEW)


class Field:
    def __init__(self):
        assert IMAGES, "images=... required"
        self.img = [load_sprite(p) for p in IMAGES]
        self.S = build_field(len(self.img))
        tt = np.linspace(-60, 60, 120001)
        self._tt = tt
        for s_ in self.S:                              # slowed side clock, per cluster
            ext = max(abs(s_["x"]) / A_HALF[0], abs(s_["y"]) / A_HALF[1])   # depth at which its centre leaves A
            s_["D0"] = ext
            Dt = np.array([s_["z"] - cam_z(t) for t in tt], np.float64)
            # side depth: same as real depth while D >= D0, then shrinks SIDE_SLOW x slower (eased)
            gp = 1 / SIDE_SLOW + (1 - 1 / SIDE_SLOW) * ss(ext - V * SIDE_EASE, ext, Dt)
            dD = np.diff(Dt, prepend=Dt[0])
            Ds = np.where(Dt >= ext, Dt, 0.0)
            i0 = int(np.argmax(Dt < ext)) if (Dt < ext).any() else len(tt)
            if i0 < len(tt):
                acc = ext + np.cumsum(np.concatenate([[0], (gp * dD)[i0 + 1:]]))
                Ds[i0:] = acc
            s_["Dside"] = Ds

    def depth(self, s_, t, side):
        if side:
            return float(np.interp(t, self._tt, s_["Dside"]))
        return float(s_["z"] - cam_z(t))

    def render(self, Sf, t, shutter):
        H, W = Sf["H"], Sf["W"]
        rgb = np.zeros((H, W, 3), np.float32); alpha = np.zeros((H, W), np.float32)
        fade = float(ss(0, FADE_IN, t)) * float(ss(CLIP_S, CLIP_S - FADE_OUT, t))
        if fade <= 0: return rgb, alpha
        items = []
        for s_ in self.S:
            D = self.depth(s_, t, Sf["side"])
            if D > 60:
                items.append((D, s_))
        for D, s_ in sorted(items, key=lambda a: -a[0]):          # far to near
            im = self.img[s_["img"]]
            R = s_["R"]
            # quick reject: sprite circle (radius 1.45 R) in direction space vs the surface's direction range
            cx, cy, rr = s_["x"] / D, s_["y"] / D, 1.45 * R / D
            if cx + rr < Sf["pmin"][0] or cx - rr > Sf["pmax"][0] or cy + rr < Sf["pmin"][1] or cy - rr > Sf["pmax"][1]:
                continue
            # pixels that can see it (coarse grid -> bounding box)
            g = 8
            sub = (Sf["px"][::g, ::g] - cx) ** 2 + (Sf["py"][::g, ::g] - cy) ** 2 < rr * rr
            if not sub.any(): continue
            rows = np.nonzero(sub.any(1))[0]; cols = np.nonzero(sub.any(0))[0]
            r0, r1 = max(0, rows[0] * g - g), min(H, rows[-1] * g + 2 * g)
            c0, c1 = max(0, cols[0] * g - g), min(W, cols[-1] * g + 2 * g)
            pxw, pyw = Sf["px"][r0:r1, c0:c1], Sf["py"][r0:r1, c0:c1]
            # level of detail: image px per output px
            scale = im["half"] / R                                  # image px per world unit at the sprite plane
            ipp = scale * D * Sf["dp"]
            lv = int(np.clip(np.floor(np.log2(max(ipp, 1e-3)) + .25), 0, len(im["pyr"]) - 1))
            tex = im["pyr"][lv]; f = 2.0 ** -lv
            # motion blur: sub-samples across the shutter, enough to keep steps under ~1.5 px
            D1 = self.depth(s_, t + shutter, Sf["side"])
            move = (abs(cx) + rr) * abs(D - max(D1, 1.0)) / max(D1, 1.0) / Sf["dp"]
            ns = int(np.clip(np.ceil(move / 1.5), 1, 8))
            acc = None
            for j in range(ns):
                tt = t + shutter * (j + .5) / ns
                Dj = max(self.depth(s_, tt, Sf["side"]), 1.0)
                ang = s_["rot0"] + s_["spin"] * tt
                ca, sa = np.cos(ang), np.sin(ang)
                wx = pxw * Dj - s_["x"]; wy = pyw * Dj - s_["y"]          # world offset from the cluster's hole
                lx = (wx * ca + wy * sa) * scale; ly = (-wx * sa + wy * ca) * scale
                if s_["mirror"]: lx = -lx
                mx = ((im["hx"] + lx) * f).astype(np.float32); my = ((im["hy"] - ly) * f).astype(np.float32)
                smp = cv2.remap(tex, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
                acc = smp if acc is None else acc + smp
            acc /= ns
            # far clusters fade up out of nothing; near-plane fade so nothing pops when it reaches the viewer
            k = fade * s_["gain"] * float(ss(0, 400, D))
            a = acc[..., 3] * k
            reg_rgb = rgb[r0:r1, c0:c1]; reg_a = alpha[r0:r1, c0:c1]
            reg_rgb *= (1 - a[..., None]); reg_rgb += acc[..., :3] * (IMG_GAIN * k)
            reg_a *= (1 - a); reg_a += a
        return rgb, alpha


def tone(x):
    return np.where(x < .6, x, .6 + .3 * (1 - np.exp(-(x - .6) / .3))).astype(np.float32)


def u8(x):
    return np.ascontiguousarray((np.clip(x, 0, 1) * 255 + .5).astype(np.uint8))


def enc264(w, h, fps, path):
    return subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
                             "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "24",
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
        bgs = FL[:3]
        dims = [(1280, 512), (1280, 202), (1280, 256)]
        SS = [surface(n, w, h) for n, (w, h) in zip(("A", "B", "CEIL"), dims)]
        rd = [subprocess.Popen(["ffmpeg", "-loglevel", "error", "-stream_loop", "-1", "-i", p, "-f", "rawvideo",
                                "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE) for p in bgs]
        GAP = 14
        HT = sum(h for _, h in dims) + 2 * GAP
        N = int(opt("tmax", CLIP_S) * FPS)
        times = [float(x) for x in opt("times", "").split(",")] if TEST else None
        e = None if TEST else enc264(1280, HT, FPS, OUTF + ".tmp.mp4")
        for n in range(N):
            t = n / FPS
            want = (not TEST) or any(abs(t - x) < .5 / FPS for x in times)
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
