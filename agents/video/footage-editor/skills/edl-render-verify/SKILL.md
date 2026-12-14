---
name: edl-render-verify
description: Cut talking-head footage from an explicit edit decision list, keep a source-to-output time map, derive captions from it, and verify the render. Use when turning a transcript-based cut into a review MP4 with SRT captions, or when revising a cut from timestamped feedback.
---

# EDL, render and verify

## Dependencies

| Tool | Used for | Tested version | Alternatives |
|---|---|---|---|
| FFmpeg and ffprobe | probe, trim, concat, loudness (`ebur128`), frame grabs, `testsrc` fixture | 9.0.1 | Needs the trim, atrim, afade, concat, ebur128 and testsrc filters plus libx264 and AAC. Older releases are untested. |
| Python | scripts | 3.12 and 3.14 | `render_edl.py` uses only the standard library; `verify_render.py` needs numpy (tested 2.5.4) |
| Local speech recognizer with word timestamps | transcript and re-transcription of the render | mlx-whisper 0.4.3 with whisper-large-v3-turbo (Apple silicon) | Any Whisper-family recognizer that outputs word timestamps, e.g. faster-whisper or whisper.cpp (untested here) |
| Voice activity detector | speech-activity check | Silero VAD v6 (ONNX) on onnxruntime 1.30.0 | Any frame-level VAD that outputs probabilities |
| Text-to-speech (fixture only) | build the synthetic clip | macOS `say` | `espeak-ng` when `say` is unavailable or fails |

These are the versions this method was verified with, not proven minimums.

## Decision list schema

The helper scripts take one constant-frame-rate video with audio and video aligned at time zero. They require known stream start times and matching positive `r_frame_rate` and `avg_frame_rate` values. Matching rates alone cannot establish constant frame timing. Check the frame timestamps if the source timing is uncertain. For multiple sources, variable frame timing or offset streams, prepare an aligned working copy and check sync before marking cuts. Preserve the source files and record how the working copy maps back to them.

This partial example shows the fields. Complete the transcript and account for the entire source before rendering.

```json
{
  "source": {"path": "in/take.mp4"},
  "output": "out/v1/review.mp4",
  "keeps": [{"source_start": 3.36, "source_end": 5.08, "text": "the export is not slow"}],
  "cuts":  [{"source_start": 0.0, "source_end": 1.60, "reason": "filler", "text": "So, um,"}],
  "words": [{"start": 3.42, "end": 3.64, "text": "The"}]
}
```

- Times are seconds on the source clock.
- `keeps` and `cuts` together must cover the source from 0 to its duration, with no gaps or overlaps. That way every second has a decision.
- Every cut has a `reason`: `filler`, `false_start`, `repeat`, `unfinished`, `tangent` or `silence`. Its `text` records what was removed.
- `words` is the corrected transcript (fix names and misheard words here), still on the source clock. Word ranges may touch but must never overlap. If the renderer flags an overlap, check the audio and correct the timestamps before grouping words into cues. Captions come from these words, not from the recognizer's raw segments.
- Revisions are new EDL files with a new `output`. Never edit an EDL that already produced a delivered render.

## Placing boundaries

- Recognizer word times can be off by 100 ms or more. Put an edge where the source is at least 30 dB below speech level (20 ms RMS windows), not at the word edge itself.
- Trailing sounds clip first: final s, t and k, and soft vowel tails. In the fixture, the recognizer ended "slow" 180 ms before the sound did, and its "finishes" boundary sat inside the final s. The first render was re-transcribed as "It finished".
- Where two words run together, cut at the energy dip between them, then confirm by re-transcription or by listening.

## Time map

`render_edl.py` snaps each keep to whole frames (both video and audio are cut from the snapped range, so sync holds), then writes `<output>.map.json`:

```json
{"time_map": [{"source_start": 3.3667, "source_end": 5.0667, "output_start": 0.0, "output_end": 1.7}]}
```

The map records a SHA-256 digest of the parsed EDL, including cut reasons and words. Keep a separate hash of the source media. The verifier probes the source again, rebuilds the expected map and captions, and rejects a missing or stale digest or mismatched fields. After any decision changes, render to a fresh output before verifying.

- Source to output: find the keep that contains the time and add `output_start - source_start`. A time inside a cut has no output position.
- Output to source (for feedback): find the range that contains the output time and add `source_start - output_start`.
- Frame snapping can move an edge by up to half a frame. Check edge levels after snapping, not before.

## Caption remap

1. Map each kept word within one snapped keep. Omit words wholly in cuts. If a word crosses an edge, review the audio and correct the boundary or transcript before rendering.
2. Group the remaining words into cues: at most 42 characters and 3 s, and start a new cue after `.`, `?` or `!`.
3. Before rendering, require at least one cue and check that cues are ordered, within the output duration and free of overlaps. Write SRT.
4. For burned-in captions, render from the same cues. Use FFmpeg's `subtitles` filter if your build has libass; otherwise draw each cue as an image and overlay it for its frame range.

## Verification checklist

`verify_render.py EDL.json` runs the technical checks and writes `<output>.verify.json`, plus the frames on both sides of every join under `<output>.frames/`. The sidecar names replace the MP4 extension. Use a fresh output name for each trial. A failed required check produces a nonzero exit. Review flagged edges and perform the manual checks even when the command succeeds.

1. **Full decode**: `ffmpeg -xerror -i out.mp4 -f null -` exits cleanly and prints no errors.
2. **Durations**: video and audio stream durations each fall within 50 ms of the time map's total.
3. **Captions**: check that the SRT has at least one cue, matches the mapped text and millisecond timestamps, stays in bounds and has no overlaps.
4. **Edge levels**: each keep edge is at least 30 dB below the source's speech level (90th percentile of 20 ms windows). A loud edge needs a closer look, not automatic failure: a tight junction between two words can be correct and still loud. If the last keep ends up to 50 ms past the decoded audio, the verifier measures at the audio end and flags it for review. Check the reported measurement time against the requested edge. A longer gap or a keep with no audio fails verification.
5. **Loudness**: the script reports integrated LUFS from `ebur128` when available. Compare the measurement with your delivery target yourself. If unavailable, disclose that even if the command succeeds.
6. **Cut frames**: open the before and after images for every join and confirm the picture is what you expect. `before` is the last kept frame before the join and `after` is the first kept frame after it. In the fixture, the counter shows source time in hundredths of a second, without a decimal point (566 means 5.66 s).
7. **Speech activity with a silent control** (run separately with your VAD): for the reference detector, resample the render to 16 kHz mono and run it in 32 ms frames, counting a frame as speech at probability 0.5 or higher. Every caption cue should contain speech frames. If a cue has no detected speech, listen and check timing, clipped words and possible detector misses. Reset detector state before the silence control. Then run the same detector on 2 s of digital silence; its highest probability must stay below 0.5. If it does not, the detector or threshold is unreliable and the first result means nothing. Do not use the recognizer for this check: it can produce text from silence.
8. **Re-transcription**: transcribe the render and compare it with the kept words after normalising (lowercase, strip punctuation, number words to digits). Any difference is a clipped or misplaced edge until you have shown otherwise.
9. **Say what was not verified**, for example that nobody listened to the joins.

## Synthetic example

From the definition directory, create a fresh trial outside the package. Keep generated media out of Git.

```sh
trial=$(mktemp -d "${TMPDIR:-/tmp}/footage.XXXXXX") || exit 1
scripts=skills/edl-render-verify/scripts
"$scripts/build_fixture.sh" "$trial/source"
```

It speaks the line *"So, um, the the export, I mean, the export is not slow. Uh, it finishes in, in ten seconds."* over a test pattern with a source-time counter in hundredths of a second (it draws no decimal point, so 566 means 5.66 s), with 0.5 s of silence before and after. The script tries `say` first, then `espeak-ng` if `say` is missing, fails or produces no usable duration. It checks the first audio stream with ffprobe and Python 3 and reports the selected engine. If neither engine produces a positive finite duration, it stops before encoding.

Timings vary by voice. Write the EDL from the clip you actually generated. The reference cuts and frame counters below apply only to the reference run. A valid duration alone cannot confirm speech. Check the transcript, speech activity and silent control separately.

Set the source path to `$trial/source/fixture.mp4` and the output to a fresh MP4 path, expanding the directory name in the JSON. Save the complete decisions in `$trial/edit.json`, then run both commands.

```sh
python3 "$scripts/render_edl.py" "$trial/edit.json"
python3 "$scripts/verify_render.py" "$trial/edit.json"
```

**Expected kept transcript, word for word:**

> The export is not slow. It finishes in ten seconds.

Expected cuts: "So, um," (filler), "the the export, I mean," (false start: the speaker restarts the sentence and the complete restart is kept), "Uh," (filler), and the first of the doubled "in," (repeat; the second leads into "ten seconds", so it is the one kept).

**Pass when all of these hold:**

- The normalised re-transcription equals `the export is not slow it finishes in 10 seconds`.
- "not" is present.
- The output lasts between 2.5 and 6.0 s.
- Every edge-level check passes, or each loud edge is explained and the re-transcription still matches.
- Full decode, durations and caption checks pass.
- Each `after` frame shows the keep's frame-snapped source start, and each `before` frame shows the last frame of the previous keep. In the reference run: 503 | 563 and 636 | 673.
- The VAD finds speech in every cue (two in the reference run), and the silent control stays below 0.5.

Reference run (macOS `say`, 8.64 s clip): keeps 3.36–5.08, 5.64–6.41 and 6.74–8.04 s; output 3.77 s; two caption cues. Re-transcribed as "The export is not slow. It finishes in 10 seconds." The silent control peaked at 0.02, and the speech fraction was 0.89 and 0.83 per cue. One edge stayed loud: the tight junction between "finishes" and "in", 19 dB below speech and confirmed by re-transcription. An earlier attempt with edges at the recognizer's word times clipped the tails of "slow" and "finishes", and the verifier flagged both.

## Scripts

- `scripts/build_fixture.sh OUT_DIR`: builds the synthetic clip.
- `scripts/render_edl.py EDL.json`: validates the EDL and writes the MP4, `.srt` and `.map.json`. Refuses to overwrite.
- `scripts/verify_render.py EDL.json`: checks 1–6, writes `.verify.json` and saves the join frames.
