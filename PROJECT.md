# RTP Play Legendado

**Stamp:** business
(Says which Claude Max account meters this work and which GitHub account owns the repo. The Claude side is enforced by the `.claude-account` marker file in this folder, written by `claude-stamp`; keep the two in agreement.)
**Started:** 2026-10-09
**GitHub:** the repo is owned by the professorcdp organization (business). Work is done while signed in as jamminalley, Jim's own GitHub login, which is an admin of that organization. That is intended (confirmed by Jim, 2026-10-09; see docs/decisions/0001-move-to-professorcdp-org.md).

## Overview
A reference list of the programs on [RTP Play](https://www.rtp.pt/play/) that carry Portuguese captions (same-language subtitles). It's for learners of European Portuguese who want to watch while reading along. The first version was published on 12 September 2026 and has already been shared with students.

## Expected output
A single self-contained web page (no external requests, no tracking) served from GitHub Pages at https://legendado.professorcdp.com/, plus the same data as a spreadsheet (`rtp-play-legendado.csv`). Both are rebuilt every week from `pipeline/` on Jim's Mac (`pipeline/tools/weekly_local.sh`, run by launchd) and published by `.github/workflows/site.yml` (decision 0011).

## Requirements
### Must have
- List of RTP Play programs with Portuguese captions, grouped by genre, with foreign-language material at the bottom
- English translations of every title and description, which can be hidden
- A filter that hides titles RTP won't play outside Portugal
- A link to each program on RTP Play
- Already-shared links keep working
### Nice to have
- Weekly automatic rebuild of the list (done, see docs/decisions/0002-automatic-weekly-rebuild.md)

## Assumptions
- Checking only the latest episode of each program is a good enough guide to whether a show has captions.
- RTP keeps labeling the caption track *Português adaptado* and keeps its rights-check service available, so the list can be rebuilt the same way.
- Linking to RTP's pages (not hosting their content) is acceptable use.

## Out of scope
- Hosting or downloading RTP's videos or caption files; the page only links to RTP.
- Tracking or analytics on the page.

## Open questions
- How long should the old jamminalley.github.io forwarding site be kept?

## Current status
Live at https://legendado.professorcdp.com/ since 18 Oct 2026 (the old professorcdp.github.io and jamminalley.github.io addresses forward there). The list rebuilds itself every Monday from 09:00 on Jim's Mac (the job starts every hour and does nothing unless this week's rebuild is missing, so a failed run is retried within the hour; since Dec 2026: RTP blocks GitHub's machines with a bot check, decision 0011), starting each run from a clean slate (only committed data and a 24-hour page cache carry over), translates anything new and pushes; GitHub then publishes: about 720 titles in the azulejo look (light and dark, shared with NúmerosPT), American spelling, Portugal-only license labels, learner notes, English for every title and description, an embedded font (no outside requests) and a phone-friendly pinned bar. Each run that adds or removes titles opens a review issue. The Mac must be awake with the lid open on Monday mornings: closing the lid on battery pauses the run until the Mac wakes.

A stage-by-stage hardening build is under way, run by a /lead chat from SPEC.md (approved 12 Dec 2026). Stage 1 (a safety net of automated tests) is closed (Jim, 15 Dec 2026; exit report in docs/evidence/stage-1.md): 174 tests, run with `.venv/bin/python -m pytest` in `pipeline/`, an offline switch so tests never contact RTP, tests for step 5 (sections, merging seasons, Portugal-only) and step 7 (the page and spreadsheet rendered from the September snapshot), a fix so the weekly change report never matches two rows that have no program id, and GitHub now runs the tests before it publishes (a failing test stops the publish). Stage 2 (a sturdier Monday run) is under way: slice 2-01 is merged (19 Dec 2026), so the classify mode is gone from the GitHub workflow, which now uses no stored key and can only read the repository and slice 2-02 is merged too (19 Dec 2026): the rules for when a run starts are in `pipeline/tools/weekly_gate.py`, and the lock now records which process holds it, so a lock left by a killed run is taken over instead of blocking (231 tests). The new script first ran for real on 28 Dec 2026 and published (695 to 723 titles). Slice 2-03 is merged (20 Dec 2026): when RTP's bot check stops the rebuild the Mac shows a "turn off the VPN" notification, and a failing rebuild reports itself on GitHub only once a week (decision 0014; 282 tests). Slice 2-04 is merged (30 Dec 2026): a new, unreviewed title that looks foreign (RTP's "Séries Estrangeiras" tag, or the classifier's "foreign" verdict) now starts in the foreign section, and the review issue marks it "placed automatically" and asks Jim to confirm (#95, decision 0015; 355 tests). Its first real run is the Monday 4 January 2027 rebuild. Slice 2-05 is merged too (30 Dec 2026): the Mac job starts every hour, and a start with nothing to do logs one "not due" line and stops without using the network (#75; 370 tests). The hourly schedule was loaded on the Mac on 30 Dec 2026 and has ticked "not due" every hour since. All Stage 2 slices are merged; the stage's exit report waits for the Monday 4 January 2027 rebuild, the first started by the hourly schedule and the first with the auto-place step. The weekly reviews are up to date (#74, #82, #93 and #94 closed on 30 Dec 2026). One Stage 3 item was built early at Jim's request (slice 3-01, merged 19 Dec 2026): the "Sections" button that hides the section filters is now on every screen size, not just phones, and the page remembers the choice (#88; 249 tests). It has been live since 19 Dec 2026, published by a hand-run that was also the first real publish through the test step. Briefs are in docs/briefs/, and questions for Jim in DECISIONS-FOR-JIM.md.
