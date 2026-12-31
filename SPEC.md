# SPEC: RTP Play Legendado, hardening work

**Status:** final. Approved by Jim on 2026-12-12. Stage 1 may be built. Jim's decisions for Stages 2 and 3 are recorded at the end.

## What this covers
The site is live and working. This spec covers making it safer to change and making the Monday rebuild sturdier. It adds no new features to the page that visitors see, apart from two small fixes in Stage 3 one feature Jim added on 2026-12-19 (the hide-sections button on every screen size, #88), and one change to how the list is sorted into sections that Jim added on 2026-12-30 (a new title that looks foreign starts in the foreign section, #95).

## Rules for every stage
- **Tests never contact RTP or the translation service.** They run on saved sample data only (the September snapshot in `pipeline/snapshot/` and small made-up files).
- **Tests never change the real data files** in `pipeline/data/` or the published page in `pipeline/site/`.
- **Already-shared links keep working**, and the page still makes no outside requests.
- **Helpers never touch the real Monday job on Jim's Mac**, the Keychain, or GitHub settings. Those steps are done by the lead or by Jim.
- **The whole test suite is one command**, and it must pass before anything is merged.

## Stage 1: a safety net
**Why:** the project has no automated tests, so any change today is checked by hand.

**Work:**
- Set up the test tooling (pytest, a standard Python test runner).
- Test building and rendering the list from the September snapshot (#10).
- Fix the row-matching bug: a row with no programme id must never match another row (#29).
- Make GitHub run the tests before it publishes (#10).

**Exit, shown to be true:**
1. One command runs the suite, with no network, and it passes.
2. From the September snapshot the test shows 649 rows, the expected count in each section, and a rendered page with no unfilled template slot. The snapshot is older than the Portugal-only flag, so the Portugal-only count is shown on a copy of the snapshot with five rows flagged by the test: the page and the spreadsheet then show five (Jim, 2026-12-14).
3. A test shows two rows without a programme id are not treated as the same programme.
4. On GitHub, a deliberately failing test stops the publish. The lead checks this on a throwaway branch, not on the live site.

## Stage 2: a sturdier Monday run
**Why:** a failed Monday run currently waits until the next login or the next Monday.

**Work:**
- Hourly retry until this week's rebuild is in, with a lock file so two runs never overlap, and a stale lock never blocks (#75).
- When RTP shows its bot check, the Mac shows a "turn off the VPN" notification and the run is retried at the next hour (#76).
- The classify mode on GitHub can no longer work. Remove it (#77, decision 0012).
- A new title that looks foreign starts in the foreign section (#95, decision 0015). Added by Jim on 2026-12-30 after a student found a Norwegian series under Portuguese TV series; he wants it built before the hourly retry (#75). The rule:
  - It applies only to a title that has not been reviewed (not in `data/reviewed.json`) and is in none of the hand lists in `overrides.json`. Hand lists always win, `confirmed_portuguese` included.
  - If RTP's collection tags include "Séries Estrangeiras", or the classifier's verdict in `data/classify.json` is "foreign", then a title that would land in Portuguese TV series or Portuguese films goes to Foreign-language fiction, and one that would land in Documentaries (Portugal) goes to International documentaries.
  - "Cinema Internacional" on its own does not move a title.
  - A verdict of "unsure" or "portuguese" changes nothing. Kids and Nature & science are untouched (decision 0010).
  - The weekly review issue lists each title placed this way, says it was placed automatically and why, and still asks Jim to confirm. A confirmed title goes into the hand lists as today.

**Exit, shown to be true:**
1. Tests show: a run does nothing when this week's rebuild is in; does nothing when another run is going; starts when a lock is stale; and starts again after a failed run.
2. A test shows a bot-check failure produces the VPN notification message.
3. The classify mode is gone from GitHub.
4. Checked by the lead with Jim: the updated job is loaded on the Mac, an hourly tick logs "not due", and the next real Monday run publishes.
5. Tests show each point of the foreign-looking-titles rule (#95). The rule, run by the lead on the current list, moves no title that has already been reviewed. The next real Monday run works end to end, with the classifier's result available when the rule runs. `pipeline/README.md` and the review issue's wording match the new behaviour.

## Stage 3: tidy-ups
**Work:**
- The site address is set in one place only (#28).
- Rendering stops with a clear error when its input file is missing, instead of using the old 6,268 figure. The "about 1 in 12" sentence is reworded so it needs no number (#11).
- The empty-section message says the Portugal-only filter is hiding everything, when that is the cause (#41).
- A section tap no longer adds a Back-button step: Back leaves the page (#40, decision 0013).
- The "Sections" button, which hides and shows the section filters, is on every screen size, not just phones (#88). On wider screens the filters start out showing, the button hides them, and the page remembers the choice. Added by Jim on 2026-12-19 and built ahead of the rest of this stage, between Stage 2's slices, because the filters covered about half the screen on a TV.
- README lists the current spreadsheet columns and what changed since September (#30). This is a document, so the lead writes it.

**Exit, shown to be true:**
1. A test shows rendering fails clearly with no site address and with a missing input file.
2. A test shows the page no longer contains "1 in 12" or 6,268.
3. A test shows the correct empty-section message is in the page, and the lead checks it in a real browser.
4. After tapping several sections, one press of Back leaves the page, checked by the lead in a real browser.
5. The live site still loads and old links still forward, checked by the lead after publishing.
6. A test shows the page no longer hides the "Sections" button on wider screens, and the lead checks in a real browser, at desktop and TV sizes, that the button hides and shows the filters and that the phone layout works as before.

## Not in this spec
- Reviewing the weekly rebuild (#74 and its successors). That is a checking job, not a build.
- Any change to how captions are detected or how sections are assigned, other than the foreign-looking-titles rule (#95).
- Any new feature on the page, other than the hide-sections button (#88).

## Decisions made by Jim
The first three were answered on 2026-12-12 (see DECISIONS-FOR-JIM.md).
1. **#77, classify mode:** remove it from GitHub (decision 0012).
2. **#40, Back button:** Back leaves the page (decision 0013).
3. **#11, "about 1 in 12":** reword the sentence so it needs no number.
4. **#95, foreign-looking titles (2026-12-30):** a new title that looks foreign starts in the foreign section, and the weekly review confirms it or moves it back (decision 0015).
