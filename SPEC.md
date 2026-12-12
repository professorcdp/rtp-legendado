# SPEC: RTP Play Legendado, hardening work

**Status:** final. Approved by Jim on 2026-12-12. Stage 1 may be built. Stages 2 and 3 each wait for one of Jim's decisions (see "Decisions needed from Jim").

## What this covers
The site is live and working. This spec covers making it safer to change and making the Monday rebuild sturdier. It adds no new features to the page that visitors see, apart from two small fixes in Stage 3.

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
2. From the September snapshot the test shows 649 rows, the expected count in each section, the expected Portugal-only count, and a rendered page with no unfilled template slot.
3. A test shows two rows without a programme id are not treated as the same programme.
4. On GitHub, a deliberately failing test stops the publish. The lead checks this on a throwaway branch, not on the live site.

## Stage 2: a sturdier Monday run
**Why:** a failed Monday run currently waits until the next login or the next Monday.

**Work:**
- Hourly retry until this week's rebuild is in, with a lock file so two runs never overlap, and a stale lock never blocks (#75).
- When RTP shows its bot check, the Mac shows a "turn off the VPN" notification and the run is retried at the next hour (#76).
- The classify mode on GitHub can no longer work. Remove it or move it to the Mac (#77, Jim's decision below).

**Exit, shown to be true:**
1. Tests show: a run does nothing when this week's rebuild is in; does nothing when another run is going; starts when a lock is stale; and starts again after a failed run.
2. A test shows a bot-check failure produces the VPN notification message.
3. The classify mode is gone from GitHub or runs on the Mac, per Jim's decision.
4. Checked by the lead with Jim: the updated job is loaded on the Mac, an hourly tick logs "not due", and the next real Monday run publishes.

## Stage 3: tidy-ups
**Work:**
- The site address is set in one place only (#28).
- Rendering stops with a clear error when its input file is missing, instead of using the old 6,268 figure. The "about 1 in 12" sentence is reworded so it needs no number (#11).
- The empty-section message says the Portugal-only filter is hiding everything, when that is the cause (#41).
- Section buttons and the Back button (#40, Jim's decision below).
- README lists the current spreadsheet columns and what changed since September (#30). This is a document, so the lead writes it.

**Exit, shown to be true:**
1. A test shows rendering fails clearly with no site address and with a missing input file.
2. A test shows the page no longer contains "1 in 12" or 6,268.
3. A test shows the correct empty-section message is in the page, and the lead checks it in a real browser.
4. The Back button behaves as Jim decided, checked by the lead in a real browser.
5. The live site still loads and old links still forward, checked by the lead after publishing.

## Not in this spec
- Reviewing the weekly rebuild (#74 and its successors). That is a checking job, not a build.
- Any change to how captions are detected or how sections are assigned.
- Any new feature on the page.

## Decisions needed from Jim
These are tracked in DECISIONS-FOR-JIM.md.
1. **#77, classify mode:** remove it, or move it to the Mac? Needed before Stage 2.
2. **#40, Back button:** should Back return to the previous section (as today), or leave the page? Needed before Stage 3.
3. **#11, "about 1 in 12":** is rewording without a number acceptable? Assumed yes. Needed before Stage 3.
