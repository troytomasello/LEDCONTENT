"""Repack a finished ceiling video (physical layout: 960 wide, >=4800 tall, top = upstage) into the
client's 2160 x 3840 ceiling canvas (see ceiling_map.py), as H.265 10-bit with the standard master settings.
usage: repack_ceiling.py IN.mp4 OUT.mp4
"""
import sys, os, subprocess, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ceiling_map import FFMPEG_FILTER
from enc10 import CRF, PRESET
src, out = sys.argv[1], sys.argv[2]
info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries",
                                  "stream=width,height,r_frame_rate", "-of", "json", src], capture_output=True, text=True).stdout)["streams"][0]
assert info["width"] == 960 and info["height"] >= 4800, info
fps = info["r_frame_rate"].split("/")[0]
tmp = out + ".tmp.mp4"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-filter_complex", FFMPEG_FILTER.format(fps=fps),
                "-c:v", "libx265", "-preset", PRESET, "-crf", CRF, "-pix_fmt", "yuv420p10le",
                "-x265-params", "log-level=error:aq-mode=3:keyint=60:min-keyint=60:no-open-gop=1:"
                                "colorprim=bt709:transfer=bt709:colormatrix=bt709:range=limited",
                "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
                "-tag:v", "hvc1", "-movflags", "+faststart", tmp], check=True)
os.rename(tmp, out); print("DONE", out)
