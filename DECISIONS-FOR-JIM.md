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

### May the lead delete the unused API key stored on GitHub?
**Asked:** 2026-12-19, after slice 2-01
**Why it matters:** GitHub holds a copy of the Anthropic API key (the secret `ANTHROPIC_API_KEY`). Only the classify mode used it, and that mode is now gone. A stored key nobody uses is a small risk for no benefit. The Mac's own copy in the Keychain is separate and is not affected.
**Options:**
- A: delete it from GitHub. If it were ever needed again, Jim would have to paste the key in again.
- B: leave it.
**Recommended:** A, because decision 0012 already says it can go once the mode is removed.
**Meanwhile:** it stays. Nothing is blocked.

### Hourly retries: how often should a failing rebuild report itself?
**Asked:** 2026-12-19, while planning Stage 2 (slices 2-02 and 2-03)
**Why it matters:** today each failed run comments on the "Weekly rebuild FAILED" issue. Once the Mac retries every hour (#75), a problem lasting two days would mean about 48 comments, and 48 attempts on RTP.
**Options:**
- A: the first failure of the week opens the issue as now; later failed retries that week are written to the log only. The Wednesday check on GitHub still alerts if no rebuild has arrived.
- B: every failed retry comments on the issue.
- C: as A, and also stop retrying after a set number of failures in a week (for example 12).
**Recommended:** A, because one alert is enough to act on and the log keeps the detail.
**Meanwhile:** the briefs for 2-02 and 2-03 are written assuming A. Tell the lead before slice 2-02 starts if you want B or C.

## Answered

<!-- ### [Short question]
**Answered:** YYYY-MM-DD: Jim's answer, and where it was recorded. -->

### Classify mode on GitHub (#77): remove it, or move it to the Mac?
**Answered:** 2026-12-12: remove it (option A). Recorded in docs/decisions/0012-classify-mode-removed-from-github.md and SPEC.md.

### Section buttons and the Back button (#40): previous section, or leave the page?
**Answered:** 2026-12-12: Back leaves the page (option A). Recorded in docs/decisions/0013-back-button-leaves-the-page.md and SPEC.md.

### "About 1 in 12" (#11): is rewording without a number acceptable?
**Answered:** 2026-12-12: yes, reword it so it needs no number (option A). Recorded in SPEC.md.

### Stage 1 exit: the Portugal-only count cannot come from the September snapshot. Is the substitute acceptable?
**Answered:** 2026-12-14: yes, go with the five flagged rows (option A). Recorded in SPEC.md, Stage 1 exit, point 2.
