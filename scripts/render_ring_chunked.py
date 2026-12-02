"""Restart-safe renderer for the nebula ring masters: 120-frame chunks (multiples of the 60-frame closed GOP),
skipping chunks already on disk, then a lossless join. Re-run after an interruption and it carries on.
usage: render_ring_chunked.py OUTDIR SRC1,SRC2,SRC3 SCREEN [SCREEN ...]     SCREEN = A | B | CEIL
"""
import sys, os, subprocess, time
HERE = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(HERE, "nebula_ring.py")
sys.argv, OUTD, SRC, SCREENS = sys.argv, sys.argv[1], sys.argv[2], sys.argv[3:]
sys.path.insert(0, HERE)
FPS = 60
CHUNK = {"A": 60, "B": 120, "CEIL": 60}     # frames per chunk (multiples of the 60-frame GOP); small enough to finish between interruptions
CLIP_S = 39.0
NF = int(round(CLIP_S * FPS))
JOBS = {
    "A": ("NEBULA_RING_A_Upstage_3840x1536_v04_39s_60fps_HEVC10.mp4", "A 3840 1536"),
    "B": ("NEBULA_RING_B_HouseLeft_3648x576_v04_39s_60fps_HEVC10.mp4", "B 3648 576"),
    "CEIL": ("NEBULA_RING_CEILING_2160x3840map_v04_39s_60fps_HEVC10.mp4", "CEILMAP 960 4800"),
}
os.makedirs(os.path.join(OUTD, "chunks"), exist_ok=True)
log = open(os.path.join(OUTD, "done.log"), "a")


def note(m):
    log.write(time.strftime("%H:%M:%S ") + m + "\n"); log.flush(); print(m, flush=True)


for tag in SCREENS:
    out, args = JOBS[tag]
    final = os.path.join(OUTD, out)
    if os.path.exists(final): note(f"{tag} already done"); continue
    parts = []
    CH = CHUNK[tag]
    for lo in range(0, NF, CH):
        hi = min(NF, lo + CH)
        p = os.path.join(OUTD, "chunks", f"{tag}_{lo:05d}_{hi:05d}.mp4"); parts.append(p)
        if os.path.exists(p): continue
        t0 = time.time()
        r = subprocess.run(["python3", S, p] + args.split() + [f"images={SRC}", f"lo={lo}", f"hi={hi}"],
                           stdout=open(os.path.join(OUTD, f"{tag}.log"), "a"), stderr=subprocess.STDOUT)
        if r.returncode != 0 or not os.path.exists(p):
            note(f"{tag} chunk {lo} FAILED rc={r.returncode}"); sys.exit(1)
        note(f"{tag} chunk {lo}-{hi} ok ({time.time() - t0:.0f} s)")
    lst = os.path.join(OUTD, "chunks", f"{tag}.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    tmp = final + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                    "-tag:v", "hvc1", "-movflags", "+faststart", tmp], check=True)
    os.rename(tmp, final); note(f"{tag} DONE {out}")
