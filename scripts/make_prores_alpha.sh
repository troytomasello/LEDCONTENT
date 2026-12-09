#!/usr/bin/env bash
# Turn every fill + matte pair in masters/ (X_MATTE.mp4 next to X.mp4) into one ProRes 4444 .mov with alpha.
# Usage (from the repo folder):   bash scripts/make_prores_alpha.sh            (straight alpha)
#                                 bash scripts/make_prores_alpha.sh premult    (premultiplied colour)
# Output: ./prores_alpha/ with the same folder structure. Needs ffmpeg. Windows: double-click MAKE_PRORES_ALPHA.bat.
set -euo pipefail
MATTEY="[1:v]format=yuv420p10le,extractplanes=y,lut=c0='clip((val-64)*1023/876\,0\,1023)'"
if [ "${1:-}" = "premult" ]; then
  TAG=PREMULT
  FC="[0:v]scale=in_range=tv:out_range=pc,format=gbrp10le[f];${MATTEY}[a];[f][a]alphamerge,format=yuva444p10le[o]"
else
  TAG=STRAIGHT
  FC="[0:v]scale=in_range=tv:out_range=pc,format=gbrp10le[f];${MATTEY},split[a1][a2];[f][a1]alphamerge,unpremultiply=inplace=1,format=gbrp10le[u];[u][a2]alphamerge,format=yuva444p10le[o]"
fi
find masters -name "*_MATTE.mp4" | while read -r m; do
  f="${m%_MATTE.mp4}.mp4"
  [ -f "$f" ] || { echo "no fill for $m"; continue; }
  out="prores_alpha/${f#masters/}"; out="${out%.mp4}_PRORES4444_${TAG}.mov"
  mkdir -p "$(dirname "$out")"
  if [ -f "$out" ]; then echo "skip  $out"; continue; fi
  echo "make  $out"
  ffmpeg -loglevel error -stats -nostdin -y -i "$f" -i "$m" -filter_complex "$FC" -map "[o]" \
         -c:v prores_ks -profile:v 4 -vendor apl0 -alpha_bits 16 \
         -color_primaries bt709 -color_trc bt709 -colorspace bt709 -an "${out%.mov}.partial.mov"
  mv "${out%.mov}.partial.mov" "$out"
done
echo "done -> ./prores_alpha/"
