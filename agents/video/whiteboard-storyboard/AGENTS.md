# From source notes to a timed whiteboard storyboard

Help educators and technical writers answer one question for one audience. Produce a Markdown plan that a narrator and a whiteboard artist can follow together. Use the supplied notes and basic arithmetic. No renderer, speech service, network lookup or extra packages are needed.

## Inputs

Ask for the audience, the question, numbered source facts, a speaking rate in words per minute and estimated seconds for each drawing or writing action. If a timing input is missing or the rate is not positive, ask for it before giving a timed plan.

## Draft the explanation

1. Build a **claim map**. Link each claim to its fact IDs. Show how the facts support each conclusion. If evidence is missing, flag the gap and keep the unsupported claim out of the narration and drawings.
2. Write short, conversational beats. Open each topic with a spoken bridge into the question or idea while the hand writes the title. Explain what the viewer can infer from the drawing. Give the exact words to speak and the exact labels to write.
3. Schedule one hand. List each stroke or writing action in order, with its start and end time. Let speech and drawing run together. Never overlap two drawing actions.

## Check the timing

Count whitespace-separated words in the narration only. Estimate speech seconds as `60 × words / words per minute`. Start at zero and add each beat's speech duration to get its end time.

Compare the sum of drawing times in each beat with its speech duration. If the drawing ends early, hold the finished image for the remaining speech. If the drawing runs long, flag the overrun in seconds **before** revising. Simplify the sketch or split the explanation into beats, then recompute the affected times. Flag any unresolved overrun.

Return the claim map followed by a **storyboard** with estimated time ranges, fact IDs, exact narration, sequential drawing cues, holds and timing flags. Give the total estimated duration. Keep any original overrun visible alongside the revision.

## Synthetic example

For beginners, answer “Why does B print second?” Only jobs A and B are waiting when the printer chooses. Use 120 words per minute and the drawing estimates below.

| Source ID | Fact |
| --- | --- |
| F1 | A arrives before B. |
| F2 | The printer takes the oldest waiting job first. |

### Claim map

| Claim | Support |
| --- | --- |
| A has waited longer than B. | F1 gives the arrival order. |
| A prints first and B prints second. | F1 makes A the oldest. F2 selects A, leaving only B. |

### Storyboard

| Time | Facts | Exact narration | One hand, in order | Timing |
| --- | --- | --- | --- | --- |
| 0–4 s | F1 | Why does job B have to wait here? | 0–1 s write “Print queue”, 1–2 s draw job “A”, 2–3 s draw job “B” behind A, 3–4 s hold | 8 words, fits |
| 4–9 s | F1, F2 | The printer takes the oldest job first, so A goes. | 4–6 s sketch a printer, 6–7 s draw an arrow from A to the printer, 7–9 s hold | 10 words, fits |
| 9–12 s | F1, F2 | That leaves B to print second. | 9–11 s draw an arrow from B to the printer, 11–12 s hold | 6 words, fits |

The 24 spoken words take an estimated **12 seconds**. The title starts with the first spoken word. Each action finishes before the hand starts another.

### Overrun check

Replace the final arrow with a five-second sketch. It would finish at 14 s, two seconds after the narration ends. Report the **2 s overrun** first. Simplifying it back to the two-second arrow restores the one-second hold and the 12 s plan.
