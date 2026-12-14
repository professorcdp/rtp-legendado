# Brief 1-04: a row with no program id never matches another row

**Stage:** 1, a safety net (SPEC.md)
**Status:** merged
**Branch:** slice/1-04-row-matching

## Goal
The weekly change report (the list of added, removed and renamed titles that goes into each review issue) matches rows by RTP program id. Today two rows whose links have no id are treated as the same program. After this slice, a row with no id never matches another row, so such a title shows up honestly as added or removed and is never reported as a "rename" of an unrelated title.

## Facts
From SPEC.md, Stage 1:
> - Fix the row-matching bug: a row with no programme id must never match another row (#29).

> 3. A test shows two rows without a programme id are not treated as the same programme.

From SPEC.md, "Rules for every stage":
> - **Tests never contact RTP or the translation service.** They run on saved sample data only (the September snapshot in `pipeline/snapshot/` and small made-up files).
> - **Tests never change the real data files** in `pipeline/data/` or the published page in `pipeline/site/`.

How tests are run: from inside `pipeline/`, `.venv/bin/python -m pytest`. Existing tests are in `pipeline/tests/`. Code must work on Python 3.12 and 3.13.

### `pipeline/report_changes.py` today
- `pid(url)` returns the digits from a link of the form `…/play/p<digits>/…` or `…/play/zigzag/p<digits>/…`, and the text `"?"` when the link has no such part.
- `pids(r)` returns the set of `pid(u)` for the row's main link `r["u"]` and every link in `r["more"]`. **This is the bug:** a link without an id contributes `"?"`, so every row with such a link shares the id `"?"`.
- `match(rows, others)` returns, for each row index, the row in `others` that shares a pid with it.
- `line(r)` prints a row for the report, including ``pid `…` `` from `pid(r["u"])`. For a link without an id it prints ``pid `?` ``. That display stays.
- `main()` (run as `python report_changes.py PREVIOUS.json --out changes.md`):
  - reads this run's list from `DATA / "dataset.json"` and the previous list from the `PREVIOUS.json` path;
  - stops (`SystemExit`) if the new list has fewer than 70% as many rows as the old one, if more than 15 rows share one description, or if no row in the new list has `pt` true (or the Portugal-only count fell below half of the old one);
  - **added**: with `DATA / "reviewed.json"` present (`{"pids": [...]}`), every new row not in its grace period (`grace` empty or missing) that shares no pid with the reviewed list; without that file, every new row that matches no old row;
  - **gone**: every old row that matches no new row. A gone row that shares a pid with a row in `DATA / "pulled.json"` (a list of rows; only each row's main link `u` is used) is "removed by RTP"; the others are "removed";
  - **renamed**: a new row whose matching old row has a different title `n`;
  - writes the report (Markdown) to `--out`. Its first line is `Weekly rebuild on <date>: <old count> → <new count> titles, A added, B removed, C removed by RTP, D renamed, E kept without captions this week. F title(s) still without English.` Sections follow, each only when not empty, with headings `### Added (N): please check for foreign-language titles`, `### Removed (N)`, `### Removed by RTP (N)`, `### Not seen with captions since … (N)`, `### Renamed (N)`. A renamed line reads ``- renamed: **Old** → **New** (…``.
  - prints `changed=true` or `changed=false` and `untranslated=N` to standard output (renames alone give `changed=false`).
  - also reads `DATA / "classify.json"` if present, and the real `config/overrides.json` (read only).
- `report_changes.DATA` is a name imported from `common` when the module loads, so a test points it at a temporary folder with `monkeypatch.setattr(report_changes, "DATA", tmp_path)` (patching `common.DATA` is not enough here). `main()` reads its options from `sys.argv`.
- A row needs at least: `s` (a section key such as `docs`), `n` (title), `u` (link), `x` (description), `more` (list of `{"u": …}`), and for the guards one new row with `pt: 1`. Give rows `ne` and `xe` (English title and description) to keep `untranslated` at 0. Use different descriptions so the same-description guard does not fire.
- Today every real row has an id, so the report on real data must not change.
- `pipeline/step06b_grace.py` already has its own `pid`/`pids` that skip links without an id. It is not part of this slice.

### What this slice changes
- **`report_changes.pids(r)`** returns only real ids: a link without an id contributes nothing. A row with no id at all gives an empty set.
- `pid(url)` still returns `"?"` for a link without an id (it is used for display).
- Nothing else in the report changes. Because matching, the reviewed list and the pulled list all go through `pids(r)`, the consequences are:
  - a row with no id never matches any row (`match` gives it no entry);
  - without `reviewed.json`, a new row with no id is "added" and an old row with no id is "removed";
  - with `reviewed.json`, a new row with no id is always "added", even if the reviewed list happens to contain `"?"`;
  - an old row with no id is never "removed by RTP" on the strength of a `pulled.json` row that also has no id.

## Files it may touch
### Tests (test-writer)
- pipeline/tests/test_report_changes.py (new)
### Code (builder)
- pipeline/report_changes.py
### Read only (for reference)
- SPEC.md
- pipeline/common.py
- pipeline/tests/ (existing tests, for style; `test_step07_main.py` shows how a `main()` is tested)

## Out of scope
- Any other change to the report: its wording, its guards, the AI suggestions, how `line` displays a row.
- `pid(url)`: its result for a link without an id stays `"?"`.
- `step06b_grace.py`, `tools/mark_reviewed.py`, any other file.
- Making a row without an id impossible upstream (step 5).

## How it will be judged
1. `pids` of a row whose main link has no id and whose `more` has one link with id 123 is `{"123"}`. `pids` of a row with no id in any link is the empty set. A Zig Zag link `https://www.rtp.pt/play/zigzag/p55/x` gives `"55"`.
2. `pid("https://www.rtp.pt/play/")` is still `"?"`.
3. `match`: with two rows without ids in `rows` and two different rows without ids in `others`, the result is empty. Two of a thing on each side, so a fault that needs two is found.
4. `match` still works by id: a row matches the other list's row that shares its main id; a row matches through a merged season's id (`more`) on either side; a row whose main link has no id but whose `more` link has id 123 matches the other list's row with id 123.
5. `main()` without `reviewed.json`: the old list holds a row "Old no-id" with no id and the new list a different row "New no-id" with no id (plus ordinary rows with ids on both sides). The report lists "New no-id" under Added and "Old no-id" under Removed, the first line says `1 added, 1 removed`, `0 renamed`, and no `- renamed:` line mentions either title.
6. `main()` with a `reviewed.json` whose `pids` list contains `"?"` and every real id: a new row with no id is listed under Added.
7. `main()` with a `pulled.json` holding one row with no id: an old row with no id that is gone is listed under `### Removed`, and the first line says `0 removed by RTP`.
8. Unchanged behaviour, with rows that all have ids (these tests may already pass before the code is written; the test-writer says so in the report): a row with the same id and a new title is reported as renamed and `changed=false` is printed when that is the only difference; a new id is added and a missing id is removed, with `changed=true`; an old row that is gone and whose id is in `pulled.json` is "removed by RTP".
9. No test writes under `pipeline/data` or `pipeline/site` (`--out` goes to a temporary folder); the whole suite passes with `.venv/bin/python -m pytest`.
10. In the code: the change is confined to `pids` (a few lines); `pid`, `match`, `line`, `suggestion` and `main` are unchanged.

## Done or checked by the lead
- **No change on real data.** Before the test-writer starts, the lead runs today's report on the real 14 December list against the 7 December list (`--out` in a scratch folder; the script only reads `pipeline/data`). After the code, the lead runs it again the same day. Evidence: the report file and the printed lines are identical.
- After the code: run the suite, then `git status`. Evidence: no tracked file changed by the run and nothing new under `pipeline/data` or `pipeline/site`.

**Blocks this slice:** any point above not met; a failing, fake or weakened test; a file changed outside the lists above; a security, privacy or data-loss risk; a secret in the code.

## Rework
Filled in by the lead only if the reviewer blocked the slice: the blocking items, and who fixes each.

## Record
Filled in by the lead as each step finishes, and committed each time, not at the end.
- **Started from commit:** d52712d
- **Baseline for the lead's check (taken 2026-12-14, before the test-writer started):** today's report on the real 14 December list against the 7 December list (from commit e0d4907): `691 → 692 titles, 13 added, 0 removed, 8 removed by RTP, 4 renamed, 8 kept without captions this week`, `changed=true`, `untranslated=0`, a 56-line report.
- **Tests commit:** f0c852a. The test-writer wrote 14 tests in the one new file; `git status` showed only that file. Run by the lead (whole suite): `6 failed, 148 passed` (the 148 are the 140 earlier tests plus 8 new).
  - The 6 failures are the bug itself: `pids` returns `{"?", "123"}` and `{"?"}` instead of `{"123"}` and the empty set; two rows without ids match two other rows without ids; the report calls an old and a new row without ids a rename instead of `1 added, 1 removed`; a new row without an id is not added when the reviewed list holds `"?"`; an old row without an id is put under "Removed by RTP" because a pulled row also has no id.
  - 8 new tests pass already, all for existing behaviour the brief said might pass (points 1 zigzag, 2, 4 and 8).
  - No test for points 9 and 10 (lead and reviewer checks).
- **Code commit:** a96c531. The builder changed only pipeline/report_changes.py, and in it only `pids` (it now discards `"?"`; four lines, with a one-line description). `git diff f0c852a -- pipeline/tests` is empty. Run by the lead (whole suite): `154 passed in 0.56s`.
- **Reviewer verdict:** PASS, first round, nothing blocking. All 10 judging points met; its own run gave `154 passed`; `git status` was clean after the review. One other finding, not blocking:
  1. The tests read the report's summary line from what the script prints (stderr), not from the first line of the `--out` file. The two are the same today (`main()` prints `md[0]`); if they ever drifted apart the tests would not notice.
- **Checked by the lead, not the reviewer:**
  - No change on real data (2026-12-14, the same day as the baseline): the report on the real 14 December list against the 7 December list is identical to the baseline: the 56-line report file, the printed `changed=true` / `untranslated=0`, and the summary line (`cmp` reports no difference on all three).
  - After running the suite and the report, `git status` showed no tracked file changed by them and nothing new under `pipeline/data` or `pipeline/site`.
- **Issues opened:** #86 (chore, later: the tests read the summary line from the printed output, not the report file). #29 closed by this slice.
- **Merged as:** 9cf6c66 on 2026-12-14. The suite was run once more before and after the merge: `154 passed`.
