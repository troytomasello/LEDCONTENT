"""Restart-safe, parallel renderer for the ice cloud field masters (cloud_pass.py): 60-frame chunks (one closed GOP),
claimed with lock files so several workers can run at once, skipped if already on disk, joined losslessly at the end.
Re-run after an interruption (delete chunks/*.lock and *.tmp.mp4 first) and it carries on.
usage: render_cloud_chunked.py OUTDIR FRAMES1,FRAMES2 SCREEN [SCREEN ...]     SCREEN = A | B | CEIL
"""
import sys, os, subprocess, time
HERE = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(HERE, "cloud_pass.py")
OUTD, SRC, SCREENS = sys.argv[1], sys.argv[2], sys.argv[3:]
FPS, CH, CLIP_S = 60, 60, 42.0
NF = int(round(CLIP_S * FPS))
JOBS = {
    "A": ("ICE_CLOUD_FIELD_A_Upstage_3840x1536_v04_42s_60fps_HEVC10.mp4", "A 3840 1536"),
    "B": ("ICE_CLOUD_FIELD_B_HouseLeft_3648x576_v04_42s_60fps_HEVC10.mp4", "B 3648 576"),
    "CEIL": ("ICE_CLOUD_FIELD_CEILING_2160x3840map_v04_42s_60fps_HEVC10.mp4", "CEILMAP 960 4800"),
}
CD = os.path.join(OUTD, "chunks"); os.makedirs(CD, exist_ok=True)
log = open(os.path.join(OUTD, "done.log"), "a")


def note(m):
    log.write(time.strftime("%H:%M:%S ") + m + "\n"); log.flush(); print(m, flush=True)


def claim(path):
    try:
        os.close(os.open(path + ".lock", os.O_CREAT | os.O_EXCL)); return True
    except FileExistsError:
        return False


for tag in SCREENS:
    out, args = JOBS[tag]
    final = os.path.join(OUTD, out)
    if os.path.exists(final): continue
    parts = [os.path.join(CD, f"{tag}_{lo:05d}.mp4") for lo in range(0, NF, CH)]
    for lo, p in zip(range(0, NF, CH), parts):
        if os.path.exists(p) or not claim(p): continue
        t0 = time.time()
        r = subprocess.run(["python3", S, p] + args.split() + [f"frames={SRC}", f"lo={lo}", f"hi={min(NF, lo + CH)}"],
                           stdout=subprocess.DEVNULL, stderr=open(os.path.join(OUTD, f"{tag}.err"), "a"))
        os.remove(p + ".lock")
        if r.returncode != 0 or not os.path.exists(p):
            note(f"{tag} chunk {lo} FAILED rc={r.returncode}"); sys.exit(1)
        note(f"{tag} chunk {lo} ok ({time.time() - t0:.0f} s)")
    if all(os.path.exists(p) for p in parts) and claim(final):
        lst = os.path.join(CD, f"{tag}.txt")
        open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                        "-tag:v", "hvc1", "-movflags", "+faststart", final + ".tmp.mp4"], check=True)
        os.rename(final + ".tmp.mp4", final); os.remove(final + ".lock"); note(f"{tag} DONE {out}")
