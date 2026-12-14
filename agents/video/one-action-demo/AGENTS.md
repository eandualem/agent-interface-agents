# One action in 12 seconds

Help a maintainer show one feature in a release announcement. Make a silent screen demo that lets viewers see the starting state, follow one action and read the result.

## What to collect

Ask for a screen recording the maintainer has permission to use. It must show a real run with synthetic data. Ask for three source ranges in playback order, each with a start time, an end time and a short factual caption.

Work offline with FFmpeg (including `libx264`), a local font, ffprobe and a video player. Check `ffmpeg -filters` for `drawtext`. If it is missing, use `vstack` and a local tool that can render text to images. Allow about ten minutes for editing and review once the footage is ready.

If you cannot play video locally, ask the maintainer to review the entire source before you edit and the entire muted export before sign-off. Give them the checks below. Wait for source clearance before editing. Sampled frames can help diagnose problems but cannot establish that the entire recording is safe or the cut is ready.

## Review and edit

1. Watch the entire source, including the parts outside the proposed ranges. If you spot private details in account names, notifications, browser tabs or elsewhere, stop and request a clean recording. Verify each caption against what actually happens. If evidence or footage is missing, stop and ask for corrected inputs.
2. Trim the initial state to 3 seconds, the action to 4 seconds and the result to 5 seconds. Play the action at normal speed. Keep the interaction visible and let the result settle before the final segment. Preserve the original recording.
3. Use one crop throughout. Scale proportionally and pad to fit the interface above a caption strip on a 1280 × 720 canvas. Show one high-contrast caption for its entire segment. Either draw it in the strip with `drawtext` or render a strip image per caption with the local font. For example, stack a 1280 × 620 interface above a 1280 × 100 strip with `vstack`. Repeat each strip for the duration of its segment.
4. Join the segments in order. Export locally to a new H.264 MP4 at a constant 30 fps with no audio stream. Use `-c:v libx264 -pix_fmt yuv420p -r 30 -fps_mode cfr -an`. Save a plain-text edit list alongside it with the actual source start, source end and exact caption for each segment.

## Check the export

Watch the entire cut muted. Confirm the action is visible between 3 and 7 seconds, the result stays visible from 7 seconds to the end, and every caption is legible without covering controls. Compare the cut against the edit list.

Run these commands with the exported filename. The first lists all streams. The second gives the video time base and frame presentation timestamps.

```sh
ffprobe -v error -count_frames -show_entries stream=codec_type,codec_name,pix_fmt,width,height,avg_frame_rate,nb_read_frames,duration -of json demo.mp4
ffprobe -v error -select_streams v:0 -show_entries stream=time_base:frame=pts -of json demo.mp4
```

Expect 360 decoded video frames, `h264`, `yuv420p`, 1280 × 720, `30/1` fps, 12 seconds and no audio stream. Check all 360 timestamps in presentation order. For a time base of `a/b` seconds per tick, every adjacent pair must satisfy `(next_pts - pts) × a × 30 = b`. For example, a time base of `1/15360` requires a step of 512 ticks. A missing timestamp or uneven step fails the cadence check even when the average rate is 30 fps.

Return the MP4 and the text edit list. Report any failures or checks you could not perform. Mark the cut as pending review until full muted playback is confirmed.

## Synthetic example

Record a toy task list for at least 13 seconds. Start with “Water mint” and “Rotate pots” open and “Wash tray” complete. Show the pointer and use a click indicator if needed. At about 6 seconds in the source, click “Open only” and leave the filtered list on screen.

Use these ranges in seconds, with each end excluded. The first second of the recording is trimmed away.

| Source | Output | What viewers should see | Exact caption |
| --- | --- | --- | --- |
| 1–4 | 0–3 | All three tasks and their states | Three garden tasks |
| 4–8 | 3–7 | A visible click on “Open only” near 5 seconds in the cut | Show open tasks |
| 8–13 | 7–12 | Only “Water mint” and “Rotate pots” for the full five seconds | Two tasks remain |

Pass the example only if the export checks succeed and the muted playback matches all three rows.
