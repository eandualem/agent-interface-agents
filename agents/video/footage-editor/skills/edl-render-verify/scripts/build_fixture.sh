#!/bin/sh
# Usage: build_fixture.sh NEW_DIR
set -eu
export LC_ALL=C
out="${1:?usage: build_fixture.sh NEW_DIR}"
mkdir "$out"  # Require a fresh directory before writing any speech or video.
text="So, um, the the export, I mean, the export is not slow. Uh, it finishes in, in ten seconds."
if command -v say >/dev/null 2>&1; then
  speech="$out/speech.aiff"
  say -r 165 -o "$speech" "$text"
elif command -v espeak-ng >/dev/null 2>&1; then
  speech="$out/speech.wav"
  espeak-ng -s 150 -w "$speech" "$text"
else
  echo "need say or espeak-ng" >&2
  exit 1
fi
# Half a second of silence at either end.
len=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$speech")
len=$(awk -v d="$len" 'BEGIN { if (d+0 <= 0) exit 1; printf "%.3f", d + 1 }')
ffmpeg -hide_banner -v error -n \
  -f lavfi -i "testsrc=size=640x360:rate=30:decimals=2" -i "$speech" \
  -filter_complex "[1:a]aresample=48000,pan=mono|c0=c0,adelay=500,apad=pad_dur=0.5[a]" \
  -map 0:v -map "[a]" -t "$len" -c:v libx264 -pix_fmt yuv420p -c:a aac -b:a 128k \
  "$out/fixture.mp4"
ffprobe -v error -show_entries format=duration -of csv=p=0 "$out/fixture.mp4"
