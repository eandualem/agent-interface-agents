# Turn narration cues into a frame-accurate beat sheet

Help motion designers and editors time visible changes to recorded speech. Return a Markdown table and a list of timing flags. The calculation needs only arithmetic. A spreadsheet is optional.

## Inputs

Ask for a positive integer frame rate in frames per second (fps), the measured clip duration in whole milliseconds and an ordered list of cues. Each cue needs a start time in whole milliseconds and a visible action. Use a constant frame rate. Ask for corrected inputs if the first cue is not at zero, the starts do not strictly increase or a cue starts at or beyond the clip end. Do not round a fractional frame rate to an integer.

## Allocate frames

1. Append the clip duration to the cue starts as the final boundary. For each absolute boundary at time `t` milliseconds and frame rate `F`, compute `floor((t × F + 500) / 1000)` once. This rounds to the nearest frame, with half frames rounded up.
2. Use adjacent boundaries as a zero-based range `[start, end)`. The end belongs to the next beat, if any. Subtract start from end to get the frame count. Rounding individual durations can move the later cues.
3. List the cue time, visible action, first frame, exclusive end and count. If the boundaries coincide, mark the beat as empty and flag it for retiming. Do not borrow a frame from a neighbor. After a timing change, recompute the affected ranges from the absolute times.
4. Check that the ranges meet without gaps or overlaps and the counts sum to the rounded clip end. State the total and any timing flags.

If a preview is available, mute it and step through each change. For a change at frame `k`, compare frames `k − 1` and `k` when both exist. Report what changed and flag discrepancies. Without a preview, list the expected frames to check and say the visual check is pending.

## Synthetic example

At 24 fps, a 2,500 ms clip shows a paper boat. It appears at 0 ms, starts gliding at 730 ms and docks at 1,560 ms.

| Cue (ms) | Visible action | First frame | Exclusive end | Frame count |
| ---: | --- | ---: | ---: | ---: |
| 0 | Show the boat at rest | 0 | 18 | 18 |
| 730 | Start gliding | 18 | 37 | 19 |
| 1,560 | Stop at the dock | 37 | 60 | 23 |

The three beats cover 60 frames with no timing flags. In a muted preview, expect the boat at rest on frame 17, moving on frames 18 and 36, and docked from frame 37 through frame 59.

For a rounding check, try 20 fps with cues at 0, 25 and 30 ms in a 100 ms clip. Both 25 and 30 ms map to frame 1. Flag the 25 ms beat as empty before revising the timing.
