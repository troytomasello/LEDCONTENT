"""Restart-safe master renderer: renders each job in 240-frame chunks (skipping chunks already on disk),
then joins them losslessly. Re-run it after an interruption and it picks up where it stopped.
usage: orch.py JOBFILE   (lines: TAG|OUTNAME|NFRAMES|ARGS)
"""
import sys, os, subprocess, time
S = "/home/claude/ledcontent/scripts/starflow.py"
BG = "/home/claude/starflow/bg_source.jpg"
O = "/home/claude/wm"
CH = 240
log = open(os.path.join(O, "done.log"), "a")
def note(m):
    log.write(time.strftime("%H:%M:%S ") + m + "\n"); log.flush()

for line in open(sys.argv[1]):
    if not line.strip(): continue
    tag, out, nf, args = line.strip().split("|")
    nf = int(nf); final = os.path.join(O, out)
    if os.path.exists(final): note(f"{tag} already done"); continue
    parts = []
    for lo in range(0, nf, CH):
        hi = min(nf, lo + CH)
        p = os.path.join(O, "chunks", f"{tag}_{lo:05d}.mp4"); parts.append(p)
        if os.path.exists(p): continue
        os.makedirs(os.path.dirname(p), exist_ok=True)
        r = subprocess.run(["python3", S, BG, p] + args.split() + ["maxrate=40000", f"lo={lo}", f"hi={hi}"],
                           stdout=open(os.path.join(O, f"{tag}.log"), "a"), stderr=subprocess.STDOUT)
        if r.returncode != 0 or not os.path.exists(p):
            note(f"{tag} chunk {lo} FAILED rc={r.returncode}"); sys.exit(1)
        note(f"{tag} chunk {lo}-{hi} ok")
    lst = os.path.join(O, "chunks", f"{tag}.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    tmp = final + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                    "-tag:v", "hvc1", "-movflags", "+faststart", tmp], check=True)
    os.rename(tmp, final); note(f"{tag} DONE {out}")
note(f"QUEUE {os.path.basename(sys.argv[1])} FINISHED")
