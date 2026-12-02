"""Nebula ring fly-through: an Easter-egg OVERLAY (clouds on black) for the star flow.
A wispy, peach-orange ring of cloud starts far away on the main screen, grows with true perspective,
opens into a tunnel of nested rings, sweeps off the edges of A and passes along the ceiling and house left.

One 3D scene, three "windows": every surface is rendered from the same viewer position, so cloud that
leaves the top edge of A continues on the ceiling and cloud that leaves the left edge continues on B.

usage: nebula_ring.py OUT.mp4 SURFACE W H [fps=60] [preview] [test] [lo= hi=] [alpha]
  SURFACE = A | B | CEIL (physical strip, drawn horizontally with the DJ end on the left) | CEILMAP (packed 2160x3840 master)
  preview -> H.264 8-bit; otherwise H.265 10-bit master via enc10. Output is premultiplied cloud on black
             (play it on its own layer with Add or Screen). `alpha` writes the alpha as a second greyscale file.
  nebula_ring.py OUT.mp4 allscreens BG_A.mp4 BG_B.mp4 BG_CEIL.mp4   -> 1280 px review comp over the star flow previews
  test -> writes stills at a few times instead of a video.

Room geometry is ASSUMED (full-res pixels, equal pitch; 120 px = 1 ft if A is 32 ft wide). Edit GEO to match C4D.
"""
import os, sys, subprocess, numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# ---------------- timing -------------------------------------------------------------------------------
T_ARRIVE = 24.0      # s: the leading ring's hole has opened past the corners of A ("it has overtaken the main screen")
GAP = 2.0            # s between that moment and the leading ring reaching the viewer. Smaller = starts smaller, rushes more at the end
NLAYER = 8           # rings in the tunnel
SPACING = 1.1        # s between rings
CLIP_S = 39.0        # clip length (the slowed ceiling / house-left pass ends about 37 s)
FADE_IN = 2.5        # s
KEEP = 8.0           # s: the last KEEP seconds of each ring's approach are true perspective, as approved in v01
KZ = 3.0             # s: before that, the distance grows exponentially into the past, so the ring emerges from a speck
                     #    (constant zoom rate: size doubles about every KZ*ln2 = 2.1 s); continuous in size and speed at KEEP


def dist(r):
    """Warped time-to-arrival: r for r <= KEEP, then exponential (slope 1 at KEEP)."""
    return r if r <= KEEP else KEEP + KZ * (np.exp((r - KEEP) / KZ) - 1)


# ---------------- ceiling and house left: a slower pass (v04, Troy 2026-12-02) ---------------------------------
# The ceiling is about 60 ft long, so the pass along it should take longer than the rush on A. Both side surfaces
# are "linearised strips": position along the strip -> viewing angle chosen so the ring's hole edge moves at constant
# speed, and they watch the tunnel on a clock that slows by SIDE_SLOW once a ring's hole leaves A's top edge.
# Until then they see exactly what A's top edge sees, so the cloud hands over seamlessly.
SIDE_SLOW = 1.8      # x slower than the physical rate: the hole edge crosses the 4800 px ceiling in about 5 * 1.8 = 9 s
SIDE_EASE = 1.5      # s (ring clock) over which the slowdown eases in
R_END = 0.4          # ring clock (s) at which the hole edge reaches the downstage end of the ceiling
B_START = 1 / 8      # house left begins at this fraction of the ceiling (its upstage end lines up with that point)
_rr = np.linspace(-40.0, 40.0, 160001)


def _side_table(r0):
    gp = 1 / SIDE_SLOW + (1 - 1 / SIDE_SLOW) * ss(r0 - SIDE_EASE, r0, _rr)
    g = np.cumsum(gp) * (_rr[1] - _rr[0])
    return g - np.interp(r0, _rr, g) + r0      # g(r0) = r0, slope 1 above r0


def side_dist(r):
    """Ring clock for the ceiling and house left (same as A until the hole leaves A's top edge)."""
    return dist(r) if r >= R0 else float(np.interp(r, _rr, SIDE_G))
# ---------------- geometry (assumed) -------------------------------------------------------------------
GEO = dict(
    viewer_z=6000.0,     # viewer on the centre line, this far downstage of A (back of the room, so every sweep runs one way)
    ceil_y=800.0,        # ceiling height above the centre of A (top edge of A is 768)
    ceil_pitch=192.0,    # distance between the centre lines of neighbouring ceiling strips (192 = touching, like the star flow; real spacing unknown)
    b_x=2400.0,          # house-left wall: distance from the centre line
    b_y=-250.0,          # centre height of B relative to the centre of A
    b_z0=400.0,          # upstage end of B, distance downstage of A
)
A_W, A_H = 3840.0, 1536.0
B_W, B_H = 3648.0, 576.0
C_L, C_W = 4800.0, 960.0
Q_TOP = (A_H / 2) / GEO["viewer_z"]                  # viewing angle of A's top edge (centre)
TAU = GAP * np.hypot(A_W / 2, A_H / 2) / GEO["viewer_z"]
R0 = TAU / Q_TOP                                     # ring clock when the leading ring's hole leaves A's top edge (~5.4 s)
# ---------------- ring shape -----------------------------------------------------------------------------
# Ring source: procedural (default) or Troy's images on black: images=a.jpg,b.jpg,c.jpg (any flag position)
IMAGES = [a.split("=", 1)[1].split(",") for a in sys.argv if a.startswith("images=")]
IMAGES = IMAGES[0] if IMAGES else []
TW = 4096 if IMAGES else 8192        # texels around the ring (log-polar texture, conformal: equal scale both ways)
DL = 2 * np.pi / TW
RLO, RHI = 0.62, 2.45            # radius range of the texture, in units of the hole radius
TH = int(np.ceil(np.log(RHI / RLO) / DL))
ROUT = 1.4                       # where the body of the ring ends (hole radius = 1); thin wisps reach further
# peach / orange
DEEP = np.array([1.0, .44, .26], np.float32)
MID = np.array([1.0, .62, .42], np.float32)
LIGHT = np.array([1.0, .82, .68], np.float32)
IMG_GAIN = 0.7                   # image rings: overall level (LED cap; the tone curve adds a soft shoulder)


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def snoise(seed, beta, lo=0.0, hi=0.0, aniso=1.0, ang=0.0):
    """Periodic spectral noise on the log-polar texture. Frequencies are in cycles around the ring.
    aniso > 1 stretches features along direction `ang` (radians from the circumferential direction)."""
    r = np.random.default_rng(seed)
    fy = np.fft.fftfreq(TH)[:, None] * TW          # cycles per TW texels (same unit as fx => isotropic)
    fx = np.fft.rfftfreq(TW)[None, :] * TW
    c, s_ = np.cos(ang), np.sin(ang)
    fa = fx * c + fy * s_                           # along the stretch direction
    fb = -fx * s_ + fy * c
    f = np.sqrt((fa * aniso) ** 2 + fb ** 2); f[0, 0] = 1
    spec = (r.standard_normal(f.shape) + 1j * r.standard_normal(f.shape)) * f ** -beta
    spec[0, 0] = 0
    if lo: spec *= 1 - np.exp(-(f / lo) ** 2)
    if hi: spec *= np.exp(-(f / hi) ** 2)
    n = np.fft.irfft2(spec, s=(TH, TW))
    a, b = np.percentile(n[::4, ::4], [1, 99])
    return np.clip((n - a) / (b - a), 0, 1).astype(np.float32)


def wrapmap(img, dx, dy):
    yy, xx = np.mgrid[0:TH, 0:TW].astype(np.float32)
    return cv2.remap(img, (xx + dx) % TW, (yy + dy) % TH, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)


def ring_texture(seed):
    """Density (0..1) of one wispy ring in log-polar space: rows = ln(radius), cols = angle."""
    sp = 0.22 + 0.12 * np.sin(seed * 1.7)           # spiral angle of the strands (mostly around the ring)
    body = snoise(seed + 1, 1.9, lo=2.5, aniso=2.5, ang=sp)
    fil1 = snoise(seed + 2, 1.5, lo=5, hi=32, aniso=6.0, ang=sp)
    fil2 = snoise(seed + 3, 1.4, lo=16, hi=110, aniso=5.0, ang=sp + .12)
    fine = snoise(seed + 4, 1.3, lo=50, hi=380, aniso=3.0, ang=sp)
    wx = cv2.GaussianBlur(snoise(seed + 5, 2.3, lo=2) - .5, (0, 0), 6)
    wy = cv2.GaussianBlur(snoise(seed + 6, 2.3, lo=2) - .5, (0, 0), 6)
    vx = cv2.GaussianBlur(snoise(seed + 7, 2.0, lo=10) - .5, (0, 0), 3)
    vy = cv2.GaussianBlur(snoise(seed + 8, 2.0, lo=10) - .5, (0, 0), 3)
    r1 = (1 - np.abs(2 * fil1 - 1)) ** 2.4
    r2 = (1 - np.abs(2 * fil2 - 1)) ** 2.8
    fil = r1 * .75 + r2 * .6 * (.3 + .7 * r1) + .2 * fine * r1
    dx = 380 * wx + 70 * vx; dy = 170 * wy + 55 * vy
    fil = wrapmap(fil, dx, dy)
    pb = wrapmap(body, dx * .6, dy * .6)
    patch = ss(.47, .86, pb)                         # where the ring has cloud at all: leaves real gaps
    veil = cv2.GaussianBlur(ss(.38, .8, pb), (0, 0), 14)
    lnr = (np.log(RLO) + (np.arange(TH, dtype=np.float32) + .5) * DL)[:, None]
    edge = snoise(seed + 9, 1.8, lo=3, hi=60)
    lr = lnr + .26 * (edge - .5)
    env = ss(np.log(.96), np.log(1.12), lr) * ss(np.log(ROUT * 1.32), np.log(1.16), lr) ** 1.4
    hard = ss(np.log(RLO * 1.08), np.log(RLO * 1.3), lnr) * ss(np.log(RHI / 1.08), np.log(RHI / 1.3), lnr)   # texture ends at zero
    d = env * hard * (patch * (.05 + .95 * fil ** 1.15) + .07 * veil)
    return np.clip(d, 0, 1.5).astype(np.float32)


def image_texture(path):
    """Troy's ring image on black -> log-polar RGBA texture (premultiplied: the image IS the light).
    Centre = brightness-weighted centroid; unit radius = the hole (50% of peak brightness on the inner side),
    shrunk if needed so the outer wisps fit inside the texture. Alpha (how much a ring hides rings behind it)
    comes from brightness."""
    im = cv2.cvtColor(cv2.imread(path), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
    H, W = im.shape[:2]
    L = im.max(2)
    m = L > .15; yy, xx = np.nonzero(m); w = L[m]
    cx, cy = (xx * w).sum() / w.sum(), (yy * w).sum() / w.sum()
    r = np.hypot(*(np.mgrid[0:H, 0:W][::-1] - np.array([cx, cy])[:, None, None]))
    ri = r.astype(int).ravel()
    prof = np.bincount(ri, L.ravel()) / np.maximum(np.bincount(ri), 1)
    lim = int(min(cx, cy, W - cx, H - cy))
    pk = int(prof[:lim].argmax()); p = prof[pk]
    rin = int(np.argmax(prof[:pk] > p * .5)); rout = pk + int(np.argmax(prof[pk:lim] < p * .03))
    unit = max(rin, rout / 2.2)
    im = np.clip((im - 2 / 255) / (1 - 2 / 255), 0, 1)       # JPEG noise floor -> true black
    lnr = np.log(RLO) + (np.arange(TH, dtype=np.float32) + .5) * DL
    th = (np.arange(TW, dtype=np.float32) + .5) / TW * 2 * np.pi
    rr = (np.exp(lnr) * unit)[:, None]
    mx = (cx + rr * np.cos(th)[None]).astype(np.float32); my = (cy + rr * np.sin(th)[None]).astype(np.float32)
    rgb = cv2.remap(im, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    fade = (ss(np.log(RHI), np.log(RHI / 1.12), lnr) * ss(np.log(RLO), np.log(RLO * 1.12), lnr))[:, None, None]
    rgb = np.clip(rgb, 0, 1) * fade
    a = 1 - np.exp(-3.0 * rgb.max(2, keepdims=True))
    print(f"{os.path.basename(path)}: centre {cx:.0f},{cy:.0f}  hole {rin}px  outer {rout}px  unit {unit:.0f}px", flush=True)
    return np.ascontiguousarray(np.concatenate([rgb, a], 2).astype(np.float32))


def mips(tex):
    """Mip pyramid; each level gets PAD wrapped columns on both sides so sampling across the 0/360 seam is clean."""
    out = []
    lv = tex
    while True:
        out.append(np.ascontiguousarray(np.concatenate([lv[:, -PAD:], lv, lv[:, :PAD]], 1)))
        if lv.shape[1] <= 64: break
        lv = cv2.resize(lv, (lv.shape[1] // 2, lv.shape[0] // 2), interpolation=cv2.INTER_AREA)
    return out


PAD = 4


SIDE_G = _side_table(R0)


# ---------------- surfaces: world position of every pixel ------------------------------------------------
def surface(name, W, H):
    """Returns static per-pixel maps for a surface drawn at W x H."""
    jj, ii = np.mgrid[0:H, 0:W].astype(np.float32)
    u, v = (ii + .5) / W, (jj + .5) / H
    if name == "A":
        x = (u - .5) * A_W; y = (.5 - v) * A_H; z = np.zeros_like(x)
        pxs = A_W / W
    elif name == "B":                                   # right end of the image = upstage end
        x = np.full_like(u, -GEO["b_x"]); y = GEO["b_y"] + (.5 - v) * B_H; z = GEO["b_z0"] + (1 - u) * B_W
        pxs = B_W / W
    elif name in ("CEIL", "CEILPHYS"):
        if name == "CEIL":                              # horizontal strip, DJ (upstage) end on the left, FHL on top
            along, across = u, v
        else:                                           # physical 960 x 4800: top = upstage, FHL on the left
            along, across = v, u
        k = np.minimum(np.floor(across * 5), 4)
        x = (k - 2) * GEO["ceil_pitch"] + (across * 5 - k - .5) * (C_W / 5)
        y = np.full_like(x, GEO["ceil_y"]); z = along * C_L
        pxs = C_L / (W if name == "CEIL" else H)
    rho = np.hypot(x, y)
    dz = GEO["viewer_z"] - z
    q = rho / dz                                        # ring plane at distance d from the viewer is seen at radius d*q
    side = name != "A"
    if side:                                            # linearised strip (see SIDE_SLOW): zc = px along the ceiling
        if name == "B":
            zc = B_START * C_L + (1 - u) * B_W           # right end of B = upstage, lines up with 1/8 down the ceiling
        else:
            zc = along * C_L
        vc = C_L / (R0 - R_END)                         # px of ceiling per second of ring clock
        q = Q_TOP * R0 / (R0 - zc / vc)
    th = np.arctan2(y, x)
    lnq = np.log(np.maximum(q, 1e-6)).astype(np.float32)
    # texels per pixel at mip 0 (static: the log-polar mapping only shifts with distance and rotation)
    gy, gx = np.gradient(lnq)
    c, s_ = np.cos(th), np.sin(th)
    ty1, tx1 = np.gradient(c); ty2, tx2 = np.gradient(s_)
    gth = np.hypot(np.hypot(tx1, ty1), np.hypot(tx2, ty2))
    tpp = np.maximum(np.hypot(gx, gy), gth) / DL
    lod = np.log2(np.maximum(tpp, 1e-3)).astype(np.float32)
    return dict(name=name, W=W, H=H, lnq=lnq, thc=(th / (2 * np.pi)).astype(np.float32), lod=lod, pxs=pxs,
                qmin=float(q.min()), qmax=float(q.max()), dfun=side_dist if side else dist)


# ---------------- the tunnel -----------------------------------------------------------------------------
class Tunnel:
    def __init__(self):
        r = np.random.default_rng(42)
        self.L = []
        cache = os.environ.get("RING_CACHE", "")
        imgmips = [mips(image_texture(pth)) for pth in IMAGES]
        for k in range(NLAYER):
            if IMAGES:
                tm = imgmips[k % len(imgmips)]               # each image reused, rotated and mirrored differently
            else:
                f = os.path.join(cache, f"ringtex_{TW}_{k}.npy") if cache else ""
                if f and os.path.exists(f):
                    tex = np.load(f)
                else:
                    tex = ring_texture(100 + 17 * k)
                    if f: np.save(f, tex)
                tm = mips(tex)
            jit = 0 if k == 0 else r.uniform(-.2, .2)
            self.L.append(dict(
                tc=T_ARRIVE + GAP + (k + jit) * SPACING,           # when this ring reaches the viewer
                size=1.0 if k == 0 else r.uniform(.88, 1.1),        # hole radius relative to the leading ring
                rot0=r.uniform(0, 1), rot=r.uniform(1.3, 2.8) / 360.0,   # turns, turns per second (all the same way)
                warm=r.uniform(0, 1), gain=r.uniform(.85, 1.0), mips=tm,
                mirror=bool(IMAGES) and (k // max(len(IMAGES), 1)) % 2 == 1))
        # hole radius / speed: the leading ring's hole reaches the corner of A exactly at T_ARRIVE
        corner = np.hypot(A_W / 2, A_H / 2) / GEO["viewer_z"]
        self.tau = GAP * corner

    def render(self, S, t, shutter):
        """Premultiplied RGB and alpha of the whole tunnel on surface S at time t (seconds)."""
        H, W = S["H"], S["W"]
        rgb = np.zeros((H, W, 3), np.float32); alpha = np.zeros((H, W), np.float32)
        order = sorted(self.L, key=lambda l: -(l["tc"] - t))        # far to near
        for l in order:
            tau = self.tau * l["size"]
            u0 = S["dfun"](l["tc"] - t) / tau                                 # ring distance in units of (hole radius / q)
            u1 = S["dfun"](l["tc"] - t - shutter) / tau
            if u1 <= 1e-4: continue
            if u0 * S["qmax"] < RLO or u1 * S["qmin"] > RHI: continue
            lnu0 = float(np.log(u0))
            vis = np.abs(S["lnq"][::3, ::3] + lnu0 - np.log(1.3)) < np.log(1.5)
            if not vis.any():
                vis = (S["lnq"][::3, ::3] + lnu0 > np.log(RLO)) & (S["lnq"][::3, ::3] + lnu0 < np.log(RHI))
                if not vis.any(): continue
            lod = float(np.percentile(S["lod"][::3, ::3][vis], 50))
            lv = int(np.clip(round(lod - .15), 0, len(l["mips"]) - 1))
            tex = l["mips"][lv]; sc = 2.0 ** lv
            shift = abs(np.log(u0 / u1)) / DL / max(2.0 ** lod, 1.0)   # motion during the shutter, in output pixels
            ns = int(np.clip(np.ceil(shift / 1.5), 1, 10))
            dens = np.zeros((H, W) + tex.shape[2:], np.float32)
            for j in range(ns):
                f = (j + .5) / ns
                tt = t + shutter * f
                lu = float(np.log(S["dfun"](l["tc"] - tt) / tau))
                row = (S["lnq"] + (lu - np.log(RLO))) / (DL * sc) - .5
                np.clip(row, 0, tex.shape[0] - 1, out=row)
                thc = -S["thc"] if l["mirror"] else S["thc"]
                col = ((thc + (l["rot0"] + l["rot"] * tt)) % 1.0) * (TW / sc) + (PAD - .5)
                dens += cv2.remap(tex, col.astype(np.float32), row.astype(np.float32), cv2.INTER_LINEAR)
            dens /= ns
            age = l["tc"] - t
            fin = float(ss(0, FADE_IN, t))
            if dens.ndim == 3:                                         # image ring: premultiplied RGB + alpha
                depth = .66 + .34 * ss(11, 2.0, age)
                a = dens[..., 3] * fin
                rgb = rgb * (1 - a[..., None]) + dens[..., :3] * (IMG_GAIN * l["gain"] * float(depth) * fin)
                alpha = alpha * (1 - a) + a
                continue
            depth = .66 + .34 * ss(11, 2.0, age)                        # far rings a little dimmer: reads as depth
            a = (1 - np.exp(-3.4 * dens * l["gain"])) * float(ss(0, FADE_IN, t))
            k = np.clip(dens, 0, 1)[..., None]
            deep = DEEP * (1 - .25 * l["warm"]) + np.array([1.0, .42, .30], np.float32) * (.25 * l["warm"])
            col3 = deep + (MID - deep) * ss(0, .3, k) + (LIGHT - MID) * ss(.35, .9, k)
            a3 = a[..., None]
            rgb = rgb * (1 - a3) + col3 * (a3 * float(depth))
            alpha = alpha * (1 - a) + a
        return rgb, alpha


def tone(x):
    """Soft shoulder: nothing above ~0.9 (LED peak cap)."""
    return np.where(x < .6, x, .6 + .3 * (1 - np.exp(-(x - .6) / .3))).astype(np.float32)


if __name__ == "__main__":
    args = sys.argv[1:]
    OUTF, SURF = args[0], args[1]
    FL = args[2:]
    opt = lambda k, d: type(d)([f.split("=")[1] for f in FL if f.startswith(k + "=")][0]) if any(f.startswith(k + "=") for f in FL) else d
    PREVIEW, TEST, ALPHA = "preview" in FL, "test" in FL, "alpha" in FL
    TUN = Tunnel()

    def enc264(w, h, fps, path):
        return subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
                                 "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "24",
                                 "-pix_fmt", "yuv420p", "-movflags", "+faststart", path], stdin=subprocess.PIPE)

    def u8(x):
        return np.ascontiguousarray((np.clip(x, 0, 1) * 255 + .5).astype(np.uint8))

    if SURF == "allscreens":                          # review comp over the star flow previews (30 fps, 1280 wide)
        FPS = 30
        bgs = FL[:3]
        dims = [(1280, 512), (1280, 202), (1280, 256)]
        SS = [surface(n, w, h) for n, (w, h) in zip(("A", "B", "CEIL"), dims)]
        MODE = opt("blend", "screen")

        def reader(path, w, h):
            return subprocess.Popen(["ffmpeg", "-loglevel", "error", "-stream_loop", "-1", "-i", path, "-f", "rawvideo",
                                     "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        rd = [reader(p, w, h) for p, (w, h) in zip(bgs, dims)]
        GAPPX = 14
        HT = sum(h for _, h in dims) + 2 * GAPPX
        N = int(opt("tmax", CLIP_S) * FPS)
        times = [float(x) for x in opt("times", "").split(",")] if TEST else None
        e = None if TEST else enc264(1280, HT, FPS, OUTF + ".tmp.mp4")
        for n in range(N):
            t = n / FPS
            tiles = []
            want = (not TEST) or any(abs(t - x) < .5 / FPS for x in times)
            for S, r, (w, h) in zip(SS, rd, dims):
                bg = np.frombuffer(r.stdout.read(w * h * 3), np.uint8).reshape(h, w, 3)
                if not want: continue
                bg = bg.astype(np.float32) / 255
                rgb, a = TUN.render(S, t, .5 / FPS)
                rgb = tone(rgb)
                if MODE == "over": o = bg * (1 - a[..., None]) + rgb
                elif MODE == "add": o = bg + rgb
                elif MODE == "black": o = rgb
                else: o = 1 - (1 - bg) * (1 - rgb)
                tiles.append(u8(o))
            if not want:
                if TEST and t > max(times): break
                continue
            fr = np.zeros((HT, 1280, 3), np.uint8); y = 0
            for tl in tiles:
                fr[y:y + tl.shape[0]] = tl; y += tl.shape[0] + GAPPX
            if TEST:
                cv2.imwrite(OUTF.replace(".mp4", f"_{t:05.2f}s.png"), cv2.cvtColor(fr, cv2.COLOR_RGB2BGR))
            else:
                e.stdin.write(fr.tobytes())
                if n % 120 == 0: print(n, flush=True)
        for r in rd: r.kill()
        if e:
            e.stdin.close(); assert e.wait() == 0
            os.rename(OUTF + ".tmp.mp4", OUTF)
        print("DONE"); sys.exit()

    W, H = int(args[2]), int(args[3])
    FPS = opt("fps", 60)
    N = int(CLIP_S * FPS)
    LO, HI = opt("lo", 0), opt("hi", 0) or N
    S = surface("CEILPHYS" if SURF == "CEILMAP" else SURF, W, H)
    if TEST:
        for t in [float(x) for x in opt("times", "12,22,24,26").split(",")]:
            rgb, a = TUN.render(S, t, .5 / FPS)
            cv2.imwrite(OUTF.replace(".mp4", f"_{t:05.2f}s.png"), cv2.cvtColor(u8(tone(rgb)), cv2.COLOR_RGB2BGR))
        sys.exit()
    tmp = OUTF + ".tmp.mp4"
    if PREVIEW:
        e = enc264(W, H, FPS, tmp)
        for n in range(LO, HI):
            e.stdin.write(u8(tone(TUN.render(S, n / FPS, .5 / FPS)[0])).tobytes())
    else:
        from enc10 import hevc10, dither10, to16
        if SURF == "CEILMAP":
            from ceiling_map import pack, CW, CH
            assert (W, H) == (960, 4800), "CEILMAP expects the physical size 960 4800"
            e = hevc10(CW, CH, FPS, tmp, opt("maxrate", 0)); D = dither10(H, W)
        else:
            e = hevc10(W, H, FPS, tmp, opt("maxrate", 0)); D = dither10(H, W)
        ea = hevc10(e_w := (2160 if SURF == "CEILMAP" else W), e_h := (3840 if SURF == "CEILMAP" else H), FPS,
                    OUTF.replace(".mp4", "_ALPHA.mp4"), opt("maxrate", 0)) if ALPHA else None
        for n in range(LO, HI):
            rgb, a = TUN.render(S, n / FPS, .5 / FPS)
            fr = np.clip(tone(rgb) + D * (rgb.max(2, keepdims=True) > 0), 0, 1)
            am = np.repeat(a[..., None], 3, 2)
            if SURF == "CEILMAP": fr, am = pack(fr), pack(am)
            e.stdin.write(to16(fr).tobytes())
            if ea: ea.stdin.write(to16(am).tobytes())
            if n % 120 == 0: print(n, flush=True)
        if ea: ea.stdin.close(); ea.wait()
    e.stdin.close(); assert e.wait() == 0
    os.rename(tmp, OUTF); print("DONE")
