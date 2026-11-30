"""Ceiling pixel map v2 (client raster 'LED Ceiling Strips Raster and Pixel Map 2160x3840 v2', 2026-11-30).
Physical ceiling = 5 strips side by side (FHL, CHL, Center, CHR, FHR), each 192 px wide and 4800 px long
(25 tiles of 192): upstage segment = first 960 px, downstage segment = next 3840 px.
Canvas 2160 x 3840:
  downstage pieces: strip i at x = 192*i,       y = 0, 192 x 3840
  upstage pieces:   strip i at x = 960 + 192*i, y = 0, 192 x 960
Assumption (to confirm): canvas row 1 is the UPSTAGE end of both pieces, and the upstage piece
continues straight into the downstage piece.
"""
import numpy as np
CW, CH = 2160, 3840            # canvas
PW, PH = 960, 4800             # physical image: x = strip (FHL..FHR, 192 each), y = distance from upstage end
STRIPS = ["FHL", "CHL", "Center", "CHR", "FHR"]


def pack(phys):
    """phys: (4800, 960, C) array, top = upstage. Returns (3840, 2160, C) canvas, unused area black."""
    assert phys.shape[:2] == (PH, PW), phys.shape
    out = np.zeros((CH, CW) + phys.shape[2:], phys.dtype)
    out[0:3840, 0:960] = phys[960:4800, 0:960]      # downstage pieces, all five strips in one block
    out[0:960, 960:1920] = phys[0:960, 0:960]       # upstage pieces, all five strips in one block
    return out


# the same thing as an ffmpeg filter, for repacking finished videos (input = physical 960 x >=4800, top = upstage)
FFMPEG_FILTER = ("[0:v]crop=960:4800:0:0,split=2[a][b];[a]crop=960:3840:0:960[down];[b]crop=960:960:0:0[up];"
                 "color=black:s=2160x3840:r={fps},format=yuv420p10le[bg];"
                 "[bg][down]overlay=0:0:format=yuv420p10:shortest=1[t];[t][up]overlay=960:0:format=yuv420p10:shortest=1")
