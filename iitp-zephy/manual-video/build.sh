#!/usr/bin/env bash
# 녹화 프레임 → 구간별 MP4(페이드 포함) → 최종 MP4
# 사용: bash build.sh <프레임 폴더> <출력 폴더>
set -euo pipefail
FR=${1:?프레임 폴더}; OUT=${2:?출력 폴더}; mkdir -p "$OUT"
SEGS=(intro overview app rules outro)
: > "$OUT/concat.txt"
for s in "${SEGS[@]}"; do
  tmp="$OUT/_${s}_raw.mp4"
  ffmpeg -loglevel error -y -f concat -safe 0 -i "$FR/$s/list.txt" \
    -vf "fps=30,scale=1920:1080:flags=lanczos,format=yuv420p" -c:v libx264 -crf 17 -preset slow -r 30 "$tmp"
  d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$tmp")
  fo=$(python3 -c "print(max(0,$d-0.5))")
  ffmpeg -loglevel error -y -i "$tmp" -vf "fade=t=in:st=0:d=0.45,fade=t=out:st=$fo:d=0.5" \
    -c:v libx264 -crf 17 -preset slow -r 30 -pix_fmt yuv420p "$OUT/seg_${s}.mp4"
  rm -f "$tmp"
  echo "file '$OUT/seg_${s}.mp4'" >> "$OUT/concat.txt"
  echo "$s ${d}s"
done
ffmpeg -loglevel error -y -f concat -safe 0 -i "$OUT/concat.txt" -c copy -movflags +faststart "$OUT/사용안내_요약판.mp4"
