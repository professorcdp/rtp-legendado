# 12. The classify mode is removed from GitHub

**Date:** 2026-12-12
**Status:** accepted

## Context
The "classify" mode in `.github/workflows/site.yml` runs `step05d_classify.py` on GitHub. It
asks the AI which section new titles belong in, and fetches RTP program pages for credits.
Since December 2026 RTP shows GitHub's machines a bot-check page (decision 0011), so the mode
can no longer work there (#77).

## Decision
Remove the classify mode from the GitHub workflow (Jim, 2026-12-12). It is not moved to the
Mac. The work is Stage 2 of SPEC.md.

## Alternatives considered
- **Move it to the Mac**, to run alongside the Monday rebuild. More to maintain, for
  suggestions that the weekly review does not depend on.

## Consequences
- One fewer job to maintain on GitHub.
- The `ANTHROPIC_API_KEY` secret stored on GitHub is used only by this job, so it can be
  deleted once the mode is gone. That is a step for Jim or the lead, not a helper.
- `step05d_classify.py` itself stays in the repository; other code imports from it.
  It can still be run by hand on the Mac.
