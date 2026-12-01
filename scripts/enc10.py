"""Shared 10-bit H.265 encoder for all masters (what the disguise operator asked for).
Frames go in as 16-bit RGB (from float renders, dithered at 10-bit level) and come out as
HEVC Main 10, 4:2:0, BT.709 limited range, 1 s closed GOPs, tagged hvc1 for wide player support.
"""
import subprocess, numpy as np

CRF = "14"          # visually lossless for this content; ~70 MB max per 24 s master
PRESET = "fast"


def hevc10(w, h, fps, path, maxrate_kbps=0):
    vbv = f":vbv-maxrate={maxrate_kbps}:vbv-bufsize={2 * maxrate_kbps}" if maxrate_kbps else ""
    return subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb48le", "-s", f"{w}x{h}",
         "-r", str(fps), "-i", "-",
         "-vf", "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int+bicubic,format=yuv420p10le",
         "-c:v", "libx265", "-preset", PRESET, "-crf", CRF,
         "-x265-params", "log-level=error:aq-mode=3:keyint=60:min-keyint=60:no-open-gop=1:frame-threads=2:"
                         "colorprim=bt709:transfer=bt709:colormatrix=bt709:range=limited" + vbv,
         "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
         "-tag:v", "hvc1", "-movflags", "+faststart", path], stdin=subprocess.PIPE)


def dither10(h, w, seed=3):
    """Static +-0.75 LSB (10-bit) dither: hides banding in soft gradients without visible noise."""
    return ((np.random.default_rng(seed).random((h, w, 1)) - .5) / 1023 * 1.5).astype(np.float32)


def to16(img):
    return (np.clip(img, 0, 1) * 65535 + .5).astype(np.uint16)
