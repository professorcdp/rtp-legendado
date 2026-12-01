# 11. The weekly rebuild runs on Jim's Mac

**Date:** 2026-12-01
**Status:** accepted (replaces the "where it runs" part of decision 0002)

## Context
From 30 November 2026 every rebuild on GitHub Actions found 0 programs (#70). A diagnostic
run showed that RTP Play answers GitHub's data-center machines (Microsoft Azure, Virginia)
with a 3 KB "Client Challenge" page, a JavaScript bot check, served as "200 OK". From Jim's
home connection, the same requests with the same headers return the full catalog (about
8,000 programs).

## Decision
- The weekly rebuild runs on Jim's Mac. `pipeline/tools/weekly_local.sh` updates its own
  copy of the repository (in ~/Library/Application Support/rtp-legendado), runs the
  pipeline with the Mac kept awake, runs the same safety checks as before, then commits
  "Weekly rebuild of the list (date)" and pushes.
- launchd runs it on Mondays at 09:00 local time. A Mac that was asleep runs it on wake;
  a Mac that was off runs it at the next login. The script skips the run if this week's
  rebuild is already in.
- The Anthropic API key lives in the macOS Keychain, never in a file.
- GitHub no longer fetches RTP's catalog. The pushed rebuild commit triggers the workflow,
  which renders, publishes and opens the review issue, as before. A Wednesday check opens
  an issue if no rebuild commit has arrived in 8 days.
- We do **not** try to get around RTP's bot check from GitHub.
- step01 stops with "RTP returned an empty catalog or a bot-check page" instead of
  passing an empty catalog on (#71).

## Alternatives considered
- **Get around the bot check from GitHub** (a headless browser, other user agents,
  proxies). RTP has chosen to challenge automated data-center traffic; working around it
  would be an arms race and against the spirit of being a polite visitor.
- **A self-hosted GitHub runner on the Mac.** Same home connection, but it is another
  service to keep running, and it would run any workflow job on Jim's machine.
- **A small cloud server in Portugal.** Costs money, and data-center addresses may meet
  the same check.

## Consequences
- The rebuild depends on the Mac being on and logged in at some point each week. The
  Wednesday safety check catches a missed week.
- Failures are reported the same way as before: a "Weekly rebuild FAILED" issue, opened from
  the Mac with gh, which must be logged in as the business account (jamminalley).
- The HTTP traffic to RTP comes from Jim's home address, at the same polite rate as
  before (4 workers, a short pause per request).
