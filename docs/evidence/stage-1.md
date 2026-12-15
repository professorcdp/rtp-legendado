# Stage 1 report: a safety net

**Date:** 15 December 2026
**Status:** all five slices merged. Waiting for Jim to read this and close the stage.

## What Stage 1 was for
Before this stage the project had no automated tests. An automated test is a small program that checks one thing the project should do, and says pass or fail. Any change to the code that builds the list or the page had to be trusted on sight. Stage 1 added a set of 174 tests, fixed one bug in the weekly change report, and made GitHub run the tests before it publishes the site.

Nothing a visitor sees on the site changed in this stage.

## The exit, point by point
SPEC.md says Stage 1 is done when four things can be shown to be true. Each is below, with what was done to show it.

### 1. One command runs all the tests, with no network, and they pass
**Proven.**
- The command, run inside the `pipeline` folder, is `.venv/bin/python -m pytest`. On 15 December it reported `174 passed`.
- The tests cannot reach RTP. The code that downloads pages now has an "offline" switch, and the tests always run with it on. A test tries a download with the switch on and confirms it is refused, even when a saved copy of the page is available.
- The tests cannot reach the translation service either: the key it needs is removed before every test.
- The suite was also run on a fresh copy of the project, in a brand-new Python 3.12 setup (the version GitHub uses). It passed there too, so it does not rely on anything that exists only on Jim's Mac.
- Running the tests leaves the real list and the published page untouched. This was checked after every slice.

### 2. The September snapshot gives 649 rows, the expected count in each section, and a page with no unfilled slot
**Proven.**
- The saved September list was loaded and found to have 649 rows, each with a section, a title and a link.
- The page built from it has 13 sections in the right order, each with the right count (for example 227 documentaries and 72 series), and the section buttons show the same counts.
- The page has no template slot left unfilled. A second test adds an extra slot on purpose and confirms the build stops and names it.
- The spreadsheet built from it has 649 rows, in section order, with the same counts.
- **Portugal-only count.** The September list is older than the Portugal-only flag, so its own count is zero. As Jim decided on 14 December, the test flags five rows on a copy of the list. The page and the spreadsheet then both show five, and the saved list itself is not altered.
- The step that builds the list (step 5) is tested on small made-up inputs, because the snapshot is that step's result and cannot be fed back into it. 79 tests cover which section a program goes to, how seasons merge into one row, and when a title counts as Portugal-only.

### 3. Two rows without a program id are not treated as the same program
**Proven.**
- The weekly change report matches this week's titles to last week's by RTP's program id. Before the fix, every title whose link had no id shared the stand-in id "?" and so matched every other such title.
- A test gave the report two titles without ids on each side. Before the fix it matched them and called one a "rename" of the other. After the fix it matches none of them and lists them as one added and one removed.
- The report on the real lists (7 December against 14 December) is identical before and after the fix, because every real title currently has an id.

### 4. On GitHub, a deliberately failing test stops the publish
**Proven, on a throwaway branch, without touching the live site.**
- The lead pushed a temporary branch holding one extra test that always fails, and ran the publishing workflow on it by hand (run 49476337541).
- GitHub ran the tests and reported `1 failed, 174 passed`. The one failure was the deliberate test, so all 174 real tests pass on GitHub's own machine.
- The job stopped there. The steps that render the page and hand it over for publishing were skipped, and the publishing job itself was skipped.
- GitHub opened a "Weekly rebuild FAILED" issue assigned to Jim (#87), as it would for a real failure. So a blocked publish does not go unnoticed.
- The live site still said "captions checked 14 Dec 2026" afterwards, and GitHub's record of the last publish was unchanged.
- The temporary branch has been deleted and #87 closed with a note. The failing test was never part of the project.
- A second safeguard was confirmed: GitHub accepts publishing only from the `main` branch, so a run on any other branch cannot publish.

## The rules for every stage
- **Tests never contact RTP or the translation service:** held, see point 1.
- **Tests never change the real data or the published page:** held, checked by the lead after each slice.
- **Helpers never touch the Monday job, the Keychain or GitHub settings:** held. The one action on GitHub (the throwaway-branch check) was done by the lead. No setting was changed.

## How the work went
| Slice | What it added | Tests after it | Reviewer |
|---|---|---|---|
| 1-01 | Test tooling and the offline switch | 16 | PASS, first round |
| 1-02 | Tests for building the list (step 5) | 95 | PASS, first round |
| 1-03 | Tests for rendering the page and spreadsheet (step 7) | 140 | PASS, first round |
| 1-04 | The row-matching fix | 154 | PASS, first round |
| 1-05 | GitHub runs the tests before publishing | 174 | PASS, first round |

In every slice the tests were written first and shown to fail, the builder did not touch them, and a separate reviewer judged the result. No slice needed rework.

Slices 1-02 and 1-03 moved existing code into new functions so it could be tested. In both, the lead ran the step on real data before and after and found the output identical, character for character. The reworked step 5 also ran in the real Monday rebuild on 14 December, which published normally.

## What is not proven yet
- **A real Monday rebuild with the tests in the way.** The check in point 4 was a hand-run on a branch. The first real rebuild to pass through the new test step will be Monday 21 December. If it publishes as usual, that closes the gap. If a test fails that day, the site keeps the 14 December list and Jim gets a "Weekly rebuild FAILED" issue.
- **The steps that talk to RTP** (finding programs, checking captions and rights) and the translation step have no tests. They were outside this stage.
- **The Mac does not run the tests** before it pushes the weekly list. Only GitHub does. That was outside this stage.
- **The change report's other rules** (its safety stops, the AI suggestions) are tested only where the row-matching fix touched them.

## Open issues from this stage
All are small, were found by the reviewers, and are marked "later". None blocks the stage.
- #78: loading the shared code creates empty data folders.
- #79: one cache test covers one kind of response but not the other.
- #80 (bug): "other seasons" links can come out of date order in one rare case. It predates this stage.
- #81: step 5's draft mode does some work it throws away.
- #83: the count of new titles is worked out in two places.
- #84: one test could fail once if run exactly across midnight at new year.
- #85 (bug): a title with a "first seen" date in the future counts as new.
- #86: the change-report tests read the summary line from the printed output, not the report file.

Closed by this stage: #10 and #29.

## Where the detail is
One brief per slice, each with its full record, in `docs/briefs/` (`1-01` to `1-05`).
