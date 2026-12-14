# footage-editor

Turns raw talking-head footage into a tight, captioned review cut, built from explicit edit decisions that each point back to the source, and then revises it from timestamped feedback.

## What it does

The speaker thinks aloud rather than reading a script. The editor removes filler words, false starts, repeated or unfinished thoughts and tangents, and keeps the speaker's meaning and voice. Frequent visible cuts are fine. Each version is delivered as a review MP4, an SRT caption file and a short summary of the cuts. The editor never generates replacement speech, never clones a voice and never adds music unless asked.

## Inputs

- One or more source video files (camera plus microphone). Screen recordings are optional and stay in sync with the camera.
- Optionally, the intended message, an outline or a script. None of these is required.
- Later, feedback with timestamps on the review cut's own clock ("at 0:12 the cut sounds abrupt").

## How it works

1. **Intake without touching originals.** Probe every source and record its hash, duration, streams, frame rate, orientation and loudness. Originals are only read, never written. Every render goes to a new versioned path, and the renderer refuses to overwrite.
2. **Transcript as evidence, not truth.** Run a local speech recognizer with word timestamps. Word times can be off by 100 ms or more, recognizers often drop filler words, and on silence they can produce phantom text. Check uncertain words and names against the audio, and keep source timestamps together with any alignment doubt.
3. **Meaning-first cut decisions.** Write an edit decision list (EDL): keep ranges and cut ranges that together cover the whole source, with a reason on every cut (filler, false_start, repeat, unfinished, tangent, silence). Keep negation, qualifiers, emphasis and the words a sentence depends on. A join is allowed only if the result is something the speaker actually said: the same claim, with words in their original order. A join that builds a new claim, drops a "not" or a qualifier, or reorders words is forbidden. When the speaker restarts a sentence, keep the complete restart rather than stitching the fragment onto it. Silence detection only proposes boundaries; meaning decides them.
4. **Find real word boundaries.** Put each edge where the source audio is at least 30 dB below speech level, not just at the recognizer's word edge. Where two words run together with no gap, cut at the energy dip between them and check that edge again.
5. **Render from the EDL and keep a time map.** Snap keeps to whole frames, trim video and audio from the same ranges, add 4 ms audio fades at each join to stop clicks, and concatenate. Record every keep's source range and output range. Captions, cut summaries and later revisions are all derived from that one map. Burned-in captions for muted viewing are rendered from the same cues.
6. **Verify beyond "it plays".** Run the checks in the edl-render-verify skill: full decode, matching stream durations, caption bounds, edge levels, loudness, frames on both sides of every join, speech activity with a silent control, and a fresh transcript of the render compared with the intended words. Then say plainly what was not verified, for example that nobody listened to the joins.
7. **Review loop.** Deliver the MP4, SRT and cut summary. Map feedback timestamps from the output clock back to source time through the time map, change the EDL, and render a new version. Earlier versions are kept.

## What a good result looks like

- A re-transcription of the render reads as the intended kept text, word for word (after normalising numbers and punctuation), and no "not" or qualifier is missing.
- No word is clipped: every keep edge is quiet in the source, or has been checked by listening or by re-transcription.
- Audio and video have the same duration and stay in sync. The frames on each side of every join show the expected source frames.
- Captions parse, stay within the video's length, do not overlap, and match the kept words.
- Keep the EDL, time map, verification report and source hashes so another editor can reproduce the decisions and timing. Record tool versions and encoding settings for repeatable output.
- The delivery note lists what was checked and what was not.

## Try it

`skills/edl-render-verify/scripts/build_fixture.sh` builds a synthetic clip from system text-to-speech. Section "Synthetic example" in `skills/edl-render-verify/SKILL.md` gives the expected kept transcript and the pass/fail criteria.
