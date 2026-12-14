#!/bin/sh
# Usage: build_fixture.sh NEW_DIR
set -eu
export LC_ALL=C
out="${1:?usage: build_fixture.sh NEW_DIR}"
mkdir "$out"  # Require a fresh directory before writing any speech or video.
text="So, um, the the export, I mean, the export is not slow. Uh, it finishes in, in ten seconds."

# A successful synthesizer can still leave a header-only file.
clip_length() {
  duration=$(ffprobe -v error -select_streams a:0 -show_entries stream=duration -of csv=p=0 "$1") || return 1
  python3 - "$duration" <<'PY'
import math, sys
try:
    seconds = float(sys.argv[1])
except ValueError:
    sys.exit(1)
if not math.isfinite(seconds) or seconds <= 0:
    sys.exit(1)
print(f"{seconds + 1:.3f}")  # Half a second of silence at either end.
PY
}

if command -v say >/dev/null 2>&1 &&
   say -r 165 -o "$out/speech.aiff" "$text" &&
   len=$(clip_length "$out/speech.aiff"); then
  speech="$out/speech.aiff"
  echo "Using say" >&2
elif command -v espeak-ng >/dev/null 2>&1 &&
     espeak-ng -s 150 -w "$out/speech.wav" "$text" &&
     len=$(clip_length "$out/speech.wav"); then
  speech="$out/speech.wav"
  echo "Using espeak-ng" >&2
else
  echo "Neither say nor espeak-ng produced audio with a positive finite duration. Check the speech engine, ffprobe and Python 3." >&2
  exit 1
fi
ffmpeg -hide_banner -v error -n \
  -f lavfi -i "testsrc=size=640x360:rate=30:decimals=2" -i "$speech" \
  -filter_complex "[1:a]aresample=48000,pan=mono|c0=c0,adelay=500,apad=pad_dur=0.5[a]" \
  -map 0:v -map "[a]" -t "$len" -c:v libx264 -pix_fmt yuv420p -c:a aac -b:a 128k \
  "$out/fixture.mp4"
ffprobe -v error -show_entries format=duration -of csv=p=0 "$out/fixture.mp4"
