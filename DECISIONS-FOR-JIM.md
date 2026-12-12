# Decisions for Jim

Questions waiting for Jim, collected in one place so he can answer them in a batch instead of being interrupted mid-work. The lead (or the coding chat) adds them; Jim answers in chat, or by writing under the question.

When a question is answered, it moves to "Answered" with the date. A lasting decision is also recorded in the project's decision records.

## Open

<!-- Copy this block for each question. Newest at the bottom.

### [Short question]
**Asked:** YYYY-MM-DD, during [brief or stage]
**Why it matters:** one or two plain sentences.
**Options:**
- A: ...
- B: ...
**Recommended:** A, because ...
**Meanwhile:** what the lead is doing until Jim answers (the safe assumption it's working on, or "this blocks [slice]").
-->

### Classify mode on GitHub (#77): remove it, or move it to the Mac?
**Asked:** 2026-12-12, while drafting SPEC.md (Stage 2)
**Why it matters:** the classify mode asks the AI to suggest which section new titles belong in. It runs on GitHub, where RTP now shows a bot check, so it can no longer work there.
**Options:**
- A: remove it from GitHub. The ANTHROPIC_API_KEY secret stored on GitHub can then be deleted too.
- B: move it to the Mac, so it can run alongside the Monday rebuild.
**Recommended:** A, if Jim no longer uses the AI section suggestions when reviewing a rebuild. It is less to maintain and one fewer secret stored on GitHub.
**Meanwhile:** nothing is blocked yet. This blocks the last slice of Stage 2 only.

### Section buttons and the Back button (#40): previous section, or leave the page?
**Asked:** 2026-12-12, while drafting SPEC.md (Stage 3)
**Why it matters:** today every tap on a section button adds a step for the browser's Back button, so a visitor who tapped six sections presses Back six times to leave.
**Options:**
- A: Back leaves the page. The address still names the section, so shared links still work.
- B: keep it as it is. Back returns to the previous section.
**Recommended:** A, because many taps otherwise mean many Back presses.
**Meanwhile:** nothing is blocked yet. This blocks one slice of Stage 3 only.

### "About 1 in 12" (#11): is rewording without a number acceptable?
**Asked:** 2026-12-12, while drafting SPEC.md (Stage 3)
**Why it matters:** the page says "about 1 in 12" titles are Portugal-only. That figure came from a one-off check in September and will go stale.
**Options:**
- A: reword the sentence so it needs no number.
- B: work the number out from the data at each rebuild.
**Recommended:** A, because it is simpler and can never be wrong.
**Meanwhile:** the lead assumes A. This matters for one slice of Stage 3 only.

## Answered

<!-- ### [Short question]
**Answered:** YYYY-MM-DD: Jim's answer, and where it was recorded. -->
