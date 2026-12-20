# 14. A failing rebuild reports itself once a week

**Date:** 2026-12-20
**Status:** accepted

## Context
Each failed run of the weekly rebuild on Jim's Mac comments on (or opens) a "Weekly rebuild
FAILED" issue on GitHub. Stage 2 of SPEC.md makes the Mac retry every hour until the week's
rebuild is in (#75). A problem lasting two days would then mean about 48 comments.

## Decision
The first failure of a week reports itself on GitHub as before. Later failed retries in the
same week are written to the Mac's log only (Jim, 2026-12-20). A "week" starts on Monday at
09:00, the same rule that decides whether a rebuild is due. A failure counts as reported only
once GitHub accepted the report, so a failure with no network is reported by a later retry.

The "turn off the VPN" notification on the Mac (#76) is not limited: it shows on every run
that RTP's bot check stops, because it is the prompt to act.

## Alternatives considered
- **Every failed retry comments on the issue.** Nothing is missed, but one problem makes
  dozens of comments.
- **As decided, and also stop retrying after a set number of failures in a week.** Kinder to
  RTP during a long problem, but a fixed problem would then wait for the next Monday.

## Consequences
- One alert per week per problem; the detail of every retry is in
  `~/Library/Logs/rtp-legendado.log`.
- If a problem is fixed mid-week and a different one appears the same week, the second is
  not reported on GitHub. The Wednesday check on GitHub still alerts if no rebuild arrived.
- The Mac keeps trying RTP every hour for as long as the rebuild is missing.
