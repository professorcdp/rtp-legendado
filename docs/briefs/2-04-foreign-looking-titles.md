# Brief 2-04: a new title that looks foreign starts in the foreign section

**Stage:** 2, a sturdier Monday run (added to it by Jim on 2026-12-30; issue #95, decision 0015)
**Status:** merged
**Branch:** slice/2-04-foreign-looking-titles

## Goal
When the weekly rebuild finds a title that nobody has reviewed yet and that looks foreign, it puts it in the foreign section straight away instead of a Portuguese one. The weekly review issue says which titles were placed this way and why, and still asks Jim to confirm.

## Facts

### What SPEC.md says (Stage 2, quoted)
> - A new title that looks foreign starts in the foreign section (#95, decision 0015). [...] The rule:
>   - It applies only to a title that has not been reviewed (not in `data/reviewed.json`) and is in none of the hand lists in `overrides.json`. Hand lists always win, `confirmed_portuguese` included.
>   - If RTP's collection tags include "Séries Estrangeiras", or the classifier's verdict in `data/classify.json` is "foreign", then a title that would land in Portuguese TV series or Portuguese films goes to Foreign-language fiction, and one that would land in Documentaries (Portugal) goes to International documentaries.
>   - "Cinema Internacional" on its own does not move a title.
>   - A verdict of "unsure" or "portuguese" changes nothing. Kids and Nature & science are untouched (decision 0010).
>   - The weekly review issue lists each title placed this way, says it was placed automatically and why, and still asks Jim to confirm. A confirmed title goes into the hand lists as today.

Rules for every stage (SPEC.md): tests never contact RTP or the translation service; tests never change the real files in `pipeline/data/` or `pipeline/site/`; the whole suite is one command and must pass. The command, run in `pipeline/`: `.venv/bin/python -m pytest` (282 tests pass before this slice).

### How the pipeline works today
- Everything is in `pipeline/`. `run_all.py` runs the steps in the order of its `STEPS` list. The last four are: `"translate"`, `"grace period"`, `"classify"` (`step05d_classify.py --optional`), `"render"` (`step07_render.py`).
- `step05_dataset.py` decides each programme's section from RTP's own tags and the hand lists, merges seasons into rows and writes `data/dataset.json`: a list of rows. Row fields used here: `s` (section code), `n` (title), `u` (main link, e.g. `https://www.rtp.pt/play/p17515/e1/porni`), `more` (list of `{"u": ...}` for merged seasons), `x` (Portuguese description), `dk` (date as `YYYYMMDD` text, may be empty), `grace` (present only on a row kept after its captions disappeared).
- Section codes: `series` = Portuguese TV series, `film` = Portuguese films, `docs` = Documentaries (Portugal), `foreign` = Foreign-language fiction, `intl` = International documentaries, `kids`, `nature`, and others (`report_changes.SECTION_NAMES` has all the names).
- A programme id ("pid") is the number after `/play/p` (or `/play/zigzag/p`) in a link. A row's pids are those of `u` and of every link in `more`; a link with no id contributes nothing. `report_changes.pids(row)` already does this.
- `step05d_classify.py` asks the classifier about rows in `series`, `film` and `docs` and saves verdicts in `data/classify.json`: a dict whose keys are `cache_key(pid, description)` (function in `step05d_classify.py`) and whose values look like `{"pid": "17515", "n": "Porni", "verdict": "foreign", "reason": "Norwegian series", "date": "2026-12-28", ...}`. `verdict` is `"portuguese"`, `"foreign"` or `"unsure"`. It runs after `dataset.json` is built, which is why the new rule must run after it.
- `data/subtitles.json` is a working file that exists during a rebuild (not committed). It is a dict keyed by pid; each value has `"collections"`: a list of RTP's collection tags, e.g. `["Séries Estrangeiras"]`, `["Cinema Internacional"]`, `["Séries nacionais"]`.
- `data/reviewed.json` is `{"_comment": ..., "pids": ["660", ...], "log": [...]}`: the programme ids already reviewed (decision 0009).
- `config/overrides.json` holds the hand lists. Lists of pids: `foreign_fiction`, `international_documentary`, `language_and_literature`. A dict keyed by pid: `confirmed_portuguese`.
- `common.load_json(name, default=None)` and `common.save_json(name, data)` read and write files in `common.DATA`. Tests point them at a temporary folder with `monkeypatch.setattr(common, "DATA", tmp_path)` (see `tests/test_step05_main.py`). `report_changes.py` has its own `DATA` name; its tests use `monkeypatch.setattr(rc, "DATA", ...)` (see `tests/test_report_changes.py`).
- `report_changes.py` writes the text of the weekly review issue. Its "Added" section lists every published row with no reviewed pid, one line each from `line(r)`: ``- **Title** (Section name, pid `123`): URL``, followed by `suggestion(r, cache, confirmed)` for rows in `series`, `film`, `docs`. `tools/mark_reviewed.py` reads the pids back out of those lines under the `### Added` heading, so the heading and the line format must stay as they are. The intro paragraph under the heading currently says "Each shows an AI suggestion; it is never applied automatically."

### What to build

**1. A new step, `pipeline/step05e_autoplace.py`.**

Constants: `FOREIGN_TAG = "Séries Estrangeiras"`, `TARGET = {"series": "foreign", "film": "foreign", "docs": "intl"}`, and `CONFIG` (the path of `config/overrides.json`, a module-level name like the one in `step06b_grace.py`, read when `main()` runs so that a test can replace it).

A function `auto_place(rows, ov, reviewed, cache, subs)`:
- `rows`: the list of rows, changed in place. `ov`: the overrides as loaded from JSON (the three lists may be lists or sets; a missing key counts as empty). `reviewed`: a set of pids, or `None` when there is no reviewed file. `cache`: the contents of `classify.json`. `subs`: the contents of `subtitles.json`.
- It returns the list of rows it moved. It reads and writes no file and makes no network request.
- For every row it first removes any `auto` field left from earlier, so the result depends only on today's inputs.
- A row is moved only when **all** of these hold:
  1. its section `s` is `series`, `film` or `docs`;
  2. `reviewed` is not `None`, and none of the row's pids is in `reviewed`;
  3. none of the row's pids is in `foreign_fiction`, `international_documentary`, `language_and_literature` or `confirmed_portuguese`;
  4. it looks foreign: **either** some pid of the row has, in `subs[pid]["collections"]`, a tag equal to "Séries Estrangeiras" (ignoring upper/lower case and spaces at the ends), **or** the classifier's verdict for the row is `"foreign"`.
- The classifier's verdict for a row is looked up by the pid of the row's main link `u`: the entry at `cache_key(pid, row["x"])` if there is one; otherwise, among entries whose `"pid"` equals that pid, the one with the latest `"date"`. No entry means no verdict.
- A moved row gets `s = TARGET[old section]` and a new field `auto = {"from": <old section code>, "why": <text>}`. The `why` text is `RTP tags it "Séries Estrangeiras"` for the tag, `AI says foreign: <the verdict's reason>` for the verdict, and both joined by `"; "` (tag first) when both apply.
- Rows in their grace period are treated like any other row.
- "Cinema Internacional" (or any other tag) alone never moves a row. A verdict of `"unsure"` or `"portuguese"` never moves a row. Rows in `kids`, `nature` or any section other than the three above are never moved.

`main()`:
- Reads `dataset.json` (missing or empty: stop with `SystemExit("run steps 1-6 first")`), `reviewed.json` (missing: `reviewed` is `None`, so nothing moves), `classify.json` (missing: empty), `subtitles.json` (missing: empty) and the overrides at `CONFIG`.
- Calls `auto_place`, re-sorts the rows the way `step06b_grace.py` does (`key=lambda o: (o["s"], -int(o["dk"] or 0))`), saves `dataset.json`, and logs with `common.log` how many titles were placed and the name of each.
- With `--dry-run` it prints one line per row that would move (title, main pid, from section, to section, why) and writes no file.
- It never uses the network and needs no API key.

**2. `run_all.py`.** Add the step to `STEPS` as `("auto-place", [sys.executable, "step05e_autoplace.py"])`, directly after `"classify"` and before `"render"`. It is not an API step. Update the docstring's list of steps: the classify line must no longer say "(never applied)".

**3. `report_changes.py`.**
- In the "Added" list, a row that has an `auto` field gets, after its usual line, the text: `` · **placed automatically** in <name of its section now> (would be <name of the section in auto["from"]>): <auto["why"]>. Please confirm.`` Section names come from `SECTION_NAMES`.
- The `### Added (N)` heading, the first summary line of the report and the format of `line(r)` do not change.
- The intro paragraph under the heading is reworded. It must no longer contain "never applied automatically". It must say, in plain words: titles marked "placed automatically" looked foreign (RTP's "Séries Estrangeiras" tag or the AI's verdict) and are already in the foreign section; to confirm one, add its pid to `foreign_fiction` or `international_documentary`; if one is in fact Portuguese, add it to `confirmed_portuguese`, and it returns to its Portuguese section at the next rebuild (marking the issue reviewed without listing it has the same effect); the other AI suggestions ("unsure", "Portuguese") move nothing. It must state how many of the added titles were placed automatically (the count of added rows with an `auto` field). The existing instructions about `mark_reviewed.py` and about checking the titles in Portuguese series, films and documentaries stay.
- Update the module docstring to match.

**4. `pipeline/README.md`.** Add a short plain-language description of the rule (what moves, what never moves, that the review still confirms, and the `--dry-run` command), pointing to `docs/decisions/0015-foreign-looking-titles-start-in-the-foreign-section.md`.

## Files it may touch
### Tests (test-writer)
- `pipeline/tests/test_step05e_autoplace.py` (new)
- `pipeline/tests/test_report_changes_auto.py` (new)

### Code (builder)
- `pipeline/step05e_autoplace.py` (new)
- `pipeline/run_all.py`
- `pipeline/report_changes.py`
- `pipeline/README.md`

### Read only (for reference)
- `SPEC.md`, `docs/decisions/0015-foreign-looking-titles-start-in-the-foreign-section.md`, `docs/decisions/0010-nature-section-stays-mixed.md`
- `pipeline/step05_dataset.py`, `pipeline/step05d_classify.py`, `pipeline/step06b_grace.py`, `pipeline/common.py`, `pipeline/tools/mark_reviewed.py`
- `pipeline/tests/test_step05_main.py`, `pipeline/tests/test_report_changes.py`, `pipeline/tests/conftest.py`
- `pipeline/config/overrides.json`, `pipeline/data/reviewed.json`, `pipeline/data/classify.json`, `pipeline/data/dataset.json` (to see their shape; never written)

## Out of scope
- Any change to `step05_dataset.py`, `step05d_classify.py`, `step06b_grace.py`, `step07_render.py`, the page templates, `tools/`, `.github/workflows/` or `config/overrides.json`.
- Showing anything about automatic placement on the public page or in the spreadsheet.
- Moving titles on an "unsure" verdict, or on "Cinema Internacional".
- Changing what the classifier is asked, or when.
- Running the real pipeline, or anything that contacts RTP or the translation service.

## How it will be judged
1. A test shows an unreviewed row in `series` with a "foreign" verdict moves to `foreign`; the same for `film`; and one in `docs` moves to `intl`.
2. A test shows an unreviewed row tagged "Séries Estrangeiras" (through any of its pids, in any letter case) moves even with no verdict, or with an "unsure" or "portuguese" verdict.
3. A test shows a row tagged only "Cinema Internacional", with no "foreign" verdict, does not move.
4. Tests show a verdict of "unsure" or "portuguese", or no verdict, moves nothing when there is no "Séries Estrangeiras" tag.
5. Tests show a row is not moved when any of its pids (main link or a merged season) is in `reviewed`, and that nothing at all moves when `reviewed` is `None`.
6. Tests show a row is not moved when any of its pids is in `foreign_fiction`, `international_documentary`, `language_and_literature` or `confirmed_portuguese`, each tested, even with a "foreign" verdict and the tag.
7. Tests show rows in `kids`, `nature` and at least one other section (e.g. `mag`) are never moved, even with a "foreign" verdict and the tag.
8. Tests show the `auto` field of a moved row: `from` is the old section, and `why` is as specified for tag only, verdict only, and both. A row that is not moved has no `auto` field, and a leftover `auto` field on a row that no longer qualifies is removed.
9. Tests show the verdict lookup: the exact `cache_key(pid, description)` entry is used when present; otherwise the latest-dated entry with that pid.
10. Tests show a row in its grace period is moved by the same rule.
11. Tests show `main()`, on files in a temporary folder: moves the right rows, writes `dataset.json` sorted by section then newest first, stops with "run steps 1-6 first" when there is no dataset, moves nothing when `reviewed.json` is missing, works when `classify.json` and `subtitles.json` are missing, and with `--dry-run` prints the rows that would move and leaves `dataset.json` byte-for-byte unchanged.
12. A test shows `run_all.STEPS` has `"auto-place"` directly after `"classify"` and before `"render"`, running `step05e_autoplace.py`.
13. Tests show the review report: an added row with an `auto` field has "placed automatically", both section names and the reason on its line, and that line still matches the pattern `tools/mark_reviewed.py` reads (``pid `<digits>` `` under `### Added`); a row without `auto` has no such text; the intro no longer contains "never applied automatically", names `foreign_fiction`, `international_documentary` and `confirmed_portuguese`, and states the number placed automatically.
14. No test contacts the network or writes to `pipeline/data/` or `pipeline/site/`; the whole suite passes with `.venv/bin/python -m pytest`, and the 282 earlier tests are unchanged and still pass.
15. By reading: `step05e_autoplace.py` imports nothing that makes a network request at import or at run; `pipeline/README.md` describes the rule as built; the docstrings of `run_all.py` and `report_changes.py` no longer say suggestions are never applied.

## Done or checked by the lead
- **The rule on the current list.** Run `step05e_autoplace.py --dry-run` against a scratch copy of the committed data plus the Mac job's last `subtitles.json` (read-only copy). Evidence: its output. No already-reviewed title may move; if any would, list them for Jim in DECISIONS-FOR-JIM.md and stop before merging.
- **A full (non-dry) run of the step on the same scratch copy**, to show it runs on real data and what `report_changes.py` then writes. Evidence: the log line and the row count before and after.
- **The real Monday run, 4 January 2027.** Cannot be shown before merging. After it: the Mac's log shows the `auto-place` step ran after `classify`, the run pushed, and GitHub published. Recorded in the runlog as "not yet proven" until then.

**Blocks this slice:** any point above not met; a failing, fake or weakened test; a file changed outside the lists above; a security, privacy or data-loss risk; a secret in the code.

## Rework
Filled in by the lead only if the reviewer blocked the slice: the blocking items, and who fixes each.

## Record
Filled in by the lead as each step finishes, and committed each time, not at the end.
- **Started from commit:** 854a289
- **Tests commit:** da9fd97. 73 new tests in two files (62 in test_step05e_autoplace.py, 11 in test_report_changes_auto.py). Run by the lead: `8 failed, 286 passed, 61 errors`.
  - 61 error with `ModuleNotFoundError: step05e_autoplace` (the step does not exist yet); 1 fails because `"auto-place"` is not in `run_all.STEPS`; 7 fail on the review report's wording (no "placed automatically" text, "never applied automatically" still there, no count).
  - 4 new tests pass already, by design: they guard things that must not change (the line still matches what `mark_reviewed.py` reads, a row without `auto` has no such text, the `### Added (N)` heading and summary line, a grace row is not under Added).
  - Wording the tests fix, which the brief left open (the builder follows the tests): the intro states the count as "<placed> of the <added>", e.g. "1 of the 2 added titles were placed automatically", and "0 of the 1" when none; the intro contains `foreign_fiction`, `international_documentary`, `confirmed_portuguese`, "placed automatically", "Séries Estrangeiras" and `mark_reviewed.py`.
- **Code commit:** 96c142b. The builder changed `step05e_autoplace.py` (new), `run_all.py`, `report_changes.py` and `README.md`, all in `pipeline/`. Checked by the lead: no other file changed, the test files are untouched since the tests commit, and the whole suite gives `355 passed`.
  - The builder's choice, not in the brief: a row the step already moved on an earlier run over the same file (it has `auto` and sits in the target section) is judged again from the section in `auto["from"]`, so running the step twice gives the same result (a test requires that).
- **Reviewer verdict:** PASS, first round, no blocking items. All 15 judging points met; the reviewer ran the suite itself (`355 passed`) and found the working tree clean. It also confirmed `step07_render.py` never reads `auto`, so nothing about automatic placement reaches the page or the spreadsheet.
  - Other finding (1): if the step runs again over a `dataset.json` it has already processed (a resumed run, e.g. `run_all.py --from grace`), a row it moved earlier and that has since been reviewed loses `auto` but stays in the foreign section, and step 6b could save that moved row in `seen.json`. No harm in the normal Monday run, where step 5 rebuilds the list from scratch and step 6b saves rows before this step runs. Suggested fix: set `s` back to `auto["from"]` when a placed row no longer qualifies. Bug, priority later; becomes an issue.
- **Checked by the lead, not the reviewer** (30 Dec 2026, all on a scratch copy outside the project; nothing in `pipeline/data/` was changed and nothing contacted RTP):
  - **The rule on the current list.** Scratch copy of the committed `dataset.json`, `reviewed.json` and `classify.json`, plus a copy of the Mac job's `subtitles.json` from the 28 December run. `step05e_autoplace.py --dry-run` printed `0 title(s) would be placed automatically`. So no reviewed title moves (every title on the list is reviewed since today's review).
  - **A full run of the step on the same copy.** Logged `auto-place: 0 title(s) placed automatically`; 723 rows before and after, identical and in the same order. `report_changes.py` on that copy then wrote its usual report (0 added).
  - **For information: the list with the reviewed list ignored.** One title would look foreign: A Escrava Isaura (16884), the Brazilian telenovela, which RTP tags "Séries Estrangeiras". It is reviewed, so it stays put. A future Brazilian title with that tag would start in the foreign section until the review moves it back.
  - **Replay of last Monday.** The rule run on the 28 December list as it was before today's review (commit 9204346: 61 unreviewed titles, the hand lists as they were then). It would have placed 21 titles: exactly the 15 Jim put in `foreign_fiction` and the 6 he put in `international_documentary` today, Porni included. It would have placed none he left as Portuguese, and missed none he called foreign.
  - **Not yet proven: the real Monday run, 4 January 2027.** To check then: the Mac's log shows `=== auto-place ===` after `=== classify ===`, the run pushed, and GitHub published.
- **Issues opened:** #97 (bug, later), the reviewer's finding. #95 closed by this slice.
- **Merged as:** 7dc111d (30 Dec 2026). Suite on main after the merge: `355 passed`.
