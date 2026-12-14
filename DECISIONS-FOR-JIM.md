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

### Stage 1 exit: the Portugal-only count cannot come from the September snapshot. Is the substitute acceptable?
**Asked:** 2026-12-14, during brief 1-03-render-the-page
**Why it matters:** SPEC.md's Stage 1 exit says the test shows "the expected Portugal-only count" from the September snapshot. The snapshot was saved before the Portugal-only flag existed, so today's page shows 0 Portugal-only titles for it. The step 5 inputs that would let us work the flag out were never saved.
**Options:**
- A: accept two tests in its place: the snapshot renders with a Portugal-only count of 0, and a copy of the snapshot with five rows flagged by the test renders with a count of 5 (on the page and in the spreadsheet). Step 5's own Portugal-only rule is already tested in slice 1-02.
- B: also save a newer snapshot (for example today's list, 692 rows, 250-odd Portugal-only) and test its real count.
**Recommended:** A, because it proves the counting works without adding a second large sample file. B can be added later as its own slice.
**Meanwhile:** the lead is working on A. Slice 1-03 is not blocked; this only affects the wording of the Stage 1 report.

## Answered

<!-- ### [Short question]
**Answered:** YYYY-MM-DD: Jim's answer, and where it was recorded. -->

### Classify mode on GitHub (#77): remove it, or move it to the Mac?
**Answered:** 2026-12-12: remove it (option A). Recorded in docs/decisions/0012-classify-mode-removed-from-github.md and SPEC.md.

### Section buttons and the Back button (#40): previous section, or leave the page?
**Answered:** 2026-12-12: Back leaves the page (option A). Recorded in docs/decisions/0013-back-button-leaves-the-page.md and SPEC.md.

### "About 1 in 12" (#11): is rewording without a number acceptable?
**Answered:** 2026-12-12: yes, reword it so it needs no number (option A). Recorded in SPEC.md.
