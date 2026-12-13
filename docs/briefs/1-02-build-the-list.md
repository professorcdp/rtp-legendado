# Brief 1-02: tests for step 5, which builds the list

**Stage:** 1, a safety net (SPEC.md)
**Status:** merged
**Branch:** slice/1-02-build-the-list

## Goal
Step 5 (the step that decides each program's section, merges seasons into one row and marks Portugal-only titles) is covered by tests on small made-up inputs. To make that possible, its logic moves into one function that takes its inputs and returns the rows, without reading or writing any file. The list it produces from real data does not change by a single character.

## Facts
From SPEC.md, "Rules for every stage":
> - **Tests never contact RTP or the translation service.** They run on saved sample data only (the September snapshot in `pipeline/snapshot/` and small made-up files).
> - **Tests never change the real data files** in `pipeline/data/` or the published page in `pipeline/site/`.

Why made-up inputs and not the September snapshot: `pipeline/snapshot/dataset-2026-09-11.json` is the *output* of step 5 from September. The inputs step 5 reads (`subtitles.json`, `catalogue.json`) were never saved, so step 5 cannot be re-run from the snapshot. The snapshot is used in the next slice (rendering).

How tests are run: from inside `pipeline/`, `.venv/bin/python -m pytest`. `pipeline/pytest.ini` and `pipeline/tests/conftest.py` already exist (the suite runs with `RTP_OFFLINE=1`). Existing tests: `pipeline/tests/test_offline.py`, `pipeline/tests/test_snapshot.py`. Code must work on Python 3.12 and 3.13.

### Step 5 today (`pipeline/step05_dataset.py`)
`main()` does everything in one function:
1. Reads `config/overrides.json` (path in the module constant `CONFIG`) and turns every list value into a set.
2. Reads `catalogue.json`, `subtitles.json`, `rights.json`, `synopses.json` with `common.load_json` (from `common.DATA`). With no `subtitles.json` (or an empty one) it stops with `SystemExit("run steps 1-2 first")`.
3. Loops over the programs in `subtitles.json`, builds `pid_section` and groups of seasons.
4. With `--draft-only`: writes `dataset_draft.json` (`{"pid_section": ...}`) and returns.
5. Otherwise builds one row per group, sorts the rows, writes `dataset_draft.json` and `dataset.json` with `common.save_json`, and logs two summary lines.

`common.load_json` and `common.save_json` look up `common.DATA` each time they are called, so a test can point them at a temporary folder with `monkeypatch.setattr(common, "DATA", tmp_path)`. `main()` reads its options from `sys.argv` (argparse), so a test sets `sys.argv` with `monkeypatch.setattr(sys, "argv", ["step05_dataset.py"])`.

### Input shapes (all keyed by program id, "pid", a string of digits)
- `subs[pid]`: `{"has_subs": true, "vtt_stats": [120], "program_title": "…", "episodes": 10, "keywords": "RTP1|Ficção, …", "collections": ["Séries nacionais"], "desc": "…", "file_key": "/nas2.share/…"}`. `vtt_stats[0]` is the number of caption lines.
- `catalogue[pid]`: `{"title": "…", "cats": ["ficcao"], "url": "/play/p123/e456/name", "meta": "… 05 set. 2026"}`. The date is taken from the end of `meta`, in the form `05 set. 2026` (Portuguese month abbreviations; `common.date_key` parses it).
- `rights[pid]`: `{"rights": 1}` or `{"rights": 0}`; a pid may be missing.
- `synopses[pid]`: a string (the show-level description); a pid may be missing.
- `ov` (overrides, after loading): `foreign_fiction`, `international_documentary`, `language_and_literature` are sets of pids; `notes`, `page_notes`, `rename` are dicts keyed by pid; `exclude_title_pattern` is a regular expression (matched ignoring case); `min_subtitle_lines` is a number (30 in the real file). `page_notes` may be absent.

### What this slice adds (names are fixed, so tests and code agree)
- **`step05_dataset.load_overrides(path=CONFIG)`**: reads the JSON file at `path` and returns the dict with every list value turned into a set (exactly what `main()` does today).
- **`step05_dataset.build_rows(catalogue, subs, rights, synopses, ov)`**: returns a tuple `(rows, pid_section)`. It holds the logic of steps 3 and 5 above, unchanged. It reads no file, writes no file, and does not need `common.DATA` to exist. `rows` is the sorted list that `main()` writes to `dataset.json` today; `pid_section` is what goes into `dataset_draft.json`.
- **`main()`** calls those two functions. What it reads, writes and logs, and when it stops, stays exactly as today, including `--draft-only`.
- `section_for` and `channel_of` stay as they are.

### The rules `build_rows` must keep (all true of the code today)
**Left out.** A program is left out when: `has_subs` is false or missing; `vtt_stats[0]` is a whole number below `ov["min_subtitle_lines"]`; its title is empty; or its title matches `ov["exclude_title_pattern"]`. The title is `subs[pid]["program_title"]`, or else `catalogue[pid]["title"]`, HTML-unescaped twice and stripped, then replaced by `ov["rename"][pid]` if there is one.

**Sections** (first match wins, in this order):
1. pid in `foreign_fiction` → `foreign`
2. pid in `international_documentary` → `intl`
3. pid in `language_and_literature` → `lang`
4. `infantis-e-juvenis` in cats → `kids`
5. `ficcao` in cats and ("Teatro" in a collection or "Teatr" in keywords) → `stage`
6. `ficcao` in cats → `film` if a collection contains "Cinema Português", "Filmes Portugueses" or "Cinema Internacional", or if (episodes ≤ 2 and no collection contains "Séries" and the title does not contain "Minissérie"); otherwise `series`
7. `musica` in cats, or "Musicais" or "Música" in keywords, or "Concertos" in a collection → `music`
8. "Teatro" in a collection → `stage`
9. `humor` or `entretenimento` in cats → `fun`
10. `gastronomia` in cats → `food`
11. `ciencia-e-natureza` in cats, or a collection matching "Ciência e Natureza", "Ecologia" or "Ciência, Tecnologia", or the title containing "Biosfera" → `nature`
12. `informacao`, `entrevista-opiniao-e-debate`, `institucionais` or `saude` in cats, or (`outros` in cats and episodes ≥ 8) → `mag`
13. anything else → `docs`

**Merging seasons.** Programs with the same title (compared in lower case with runs of spaces collapsed) become one row. A film (`film` section) is never merged with a non-film of the same title: they stay two rows. When merged non-film programs land in different sections, the row takes the one that comes first in `PRIORITY` (`foreign, series, lang, fun, food, music, stage, kids, nature, intl, docs, mag`). The row's name is the name of the first program met.

**The row.** Seasons are sorted newest first by date. The main season is the newest, unless it is Portugal-only and another season is not: then the newest season that is not Portugal-only becomes the main one. Row fields:
- `s` section; `n` name
- `u`: main season's link, `"https://www.rtp.pt" + catalogue url`, or `https://www.rtp.pt/play/p<pid>/` when the catalogue has no url
- `d`: main season's date text (e.g. `05 set. 2026`), `""` if none; `dk`: the same as `YYYYMMDD` (`00000000` if none)
- `e`: the largest episode count among the seasons
- `c`: main season's channel (`channel_of(keywords, name)`; for keywords `"RTP1|Ficção, …"` it is `RTP1`)
- `x`: main season's description: the synopsis if `synopses` has the pid, otherwise the first 160 characters of the HTML-unescaped `desc`; runs of whitespace collapsed to one space
- `xs`: 1 if the main season's description came from `synopses`, else 0
- `note`: first non-empty `ov["notes"][pid]` among the seasons, else `""`; `tag`: the same from `ov["page_notes"]`
- `r`: main season's rights value (1, 0 or `None`); `ok`: 1 if any season has rights 1, else 0
- `pt`: 1 only if **every** season is Portugal-only, else 0. A season is Portugal-only when its `file_key` contains `/pt/`.
- `more`: the other seasons, in order, each `{"u", "d", "r", "pt"}`

**Order.** Rows are sorted by section name, then newest first (`dk` descending).

**`pid_section`.** `{pid: {"section", "episodes", "name"}}` for every program that was not left out, with the program's own section (before merging).

## Files it may touch
### Tests (test-writer)
- pipeline/tests/test_step05_sections.py (new)
- pipeline/tests/test_step05_rows.py (new)
- pipeline/tests/test_step05_main.py (new)
### Code (builder)
- pipeline/step05_dataset.py
### Read only (for reference)
- SPEC.md
- pipeline/common.py
- pipeline/config/overrides.json
- pipeline/tests/conftest.py, pipeline/tests/test_offline.py (for style)

## Out of scope
- Any change to a rule above, to the row fields, or to what `main()` reads, writes or logs. This slice moves code; it does not change behaviour. If a rule looks wrong, report it; do not fix it.
- `section_for` and `channel_of`: not changed, not renamed.
- Rendering (step 7), the snapshot, report_changes.py, the workflows.
- Any other `step*.py` file, `common.py`, `overrides.json`.

## How it will be judged
Tests for points 1 to 9 call `step05_dataset.build_rows` with made-up inputs (not `section_for` directly), so that they fail until `build_rows` exists.
1. `build_rows(catalogue, subs, rights, synopses, ov)` returns `(rows, pid_section)`. With `common.DATA` pointed at an empty temporary folder, the call works and the folder is still empty afterwards.
2. Left out: a program without `has_subs`; one with `vtt_stats[0]` below `min_subtitle_lines` (and one exactly at the minimum is kept); one with an empty title; one whose title matches `exclude_title_pattern` in a different letter case. A program with no `program_title` uses the catalogue title. `rename` replaces the name.
3. Sections: at least one made-up program for each of the 13 rules gives the section named, including both ways of being a `film` and the `series` case, and `outros` with 8 episodes (`mag`) against `outros` with 7 (`docs`).
4. Section order of the rules: a pid in `foreign_fiction` with `infantis-e-juvenis` in cats is `foreign`; a pid in `international_documentary` with `ficcao` in cats is `intl`.
5. Merging: two programs whose titles differ only in letter case and spacing become one row, with the other season in `more` and `e` the larger episode count. A film and a series with the same title stay two rows. Two merged programs in sections `docs` and `series` give a `series` row.
6. Main season: the newest season is the main link. When the newest is Portugal-only and an older one is not, the older one is the main link and the newest is in `more` with `pt` 1.
7. Portugal-only: `pt` is 1 when every season's `file_key` contains `/pt/`, and 0 when at least one does not.
8. Row fields: `u` (with a catalogue url, and the `/play/p<pid>/` fallback without one), `d` and `dk` (with a date, and `""` / `00000000` without), `c`, `x` and `xs` (synopsis; and a `desc` longer than 160 characters cut to 160, with whitespace collapsed), `note`, `tag`, `r`, `ok` (1 when only an older season has rights 1).
9. Order: rows come out sorted by section, then newest first. `pid_section` has one entry per kept program with its own `section`, `episodes` and `name`.
10. `load_overrides(path)` on a made-up file turns list values into sets and leaves other values alone. Called with no argument it reads the real `config/overrides.json` and the result has the keys `foreign_fiction`, `international_documentary`, `language_and_literature`, `notes`, `rename`, `exclude_title_pattern` and `min_subtitle_lines`.
11. `main()` with `common.DATA` pointed at a temporary folder holding made-up `catalogue.json` and `subtitles.json`: writes `dataset.json` equal to the `rows` that `build_rows` returns for the same inputs (with `load_overrides()`), and `dataset_draft.json` equal to `{"pid_section": …}`. With `--draft-only` it writes `dataset_draft.json` and no `dataset.json`.
12. `main()` with no `subtitles.json` stops with `SystemExit`. (This one may already pass before the code is written; the test-writer says so in the report.)
13. No test writes under `pipeline/data` or `pipeline/site`; the whole suite passes with `.venv/bin/python -m pytest`.
14. In the code: `main()` calls `load_overrides` and `build_rows`; the rules are not duplicated; `section_for` and `channel_of` are unchanged.

## Done or checked by the lead
- **No change on real data.** Before the builder starts, the lead runs today's step 5 on a copy of the real inputs from the 7 December rebuild (in a scratch folder, never in `pipeline/data`) and keeps `dataset.json` and `dataset_draft.json`. After the code, the lead runs the new step 5 on the same copy. Evidence: both files are byte-for-byte identical (same checksum), and the row count.
- After the code: run the suite, then `git status`. Evidence: no tracked file changed by the run and nothing new under `pipeline/data` or `pipeline/site`.

**Blocks this slice:** any point above not met; a failing, fake or weakened test; a file changed outside the lists above; a security, privacy or data-loss risk; a secret in the code.

## Rework
Filled in by the lead only if the reviewer blocked the slice: the blocking items, and who fixes each.

## Record
Filled in by the lead as each step finishes, and committed each time, not at the end.
- **Started from commit:** 3b26e4d
- **Tests commit:** 128337c. The test-writer wrote 79 tests in the 3 new files; `git status` showed only those files. Run by the lead (whole suite): `77 failed, 18 passed` (the 18 are the 16 from slice 1-01 plus 2 new).
  - All 77 fail with `AttributeError: module 'step05_dataset' has no attribute 'build_rows'` or `'load_overrides'` (the functions do not exist yet). No test calls `section_for` directly.
  - 2 new tests pass already, as judging point 12 allows: `test_main_without_subtitles_file_stops` and `test_main_with_empty_subtitles_file_stops`.
  - The test-writer says it checked its tests against a throwaway copy of step 5 in the scratchpad (outside the repository), where all 79 passed.
  - No test for point 14 (a reading check for the reviewer) or for the log lines. Possible gap it reported: a missing `vtt_stats` is not tested.
- **Baseline for the lead's check (taken before the builder started):** today's step 5 run on a scratch copy of the real 7 December inputs gave 684 rows. sha256 of `dataset.json`: `cb102cbee1d0…23e7bf47`; of `dataset_draft.json`: `773966c92865…66c7c841`.
- **Code commit:** 808706b. The builder changed only pipeline/step05_dataset.py. `git diff 128337c -- pipeline/tests` is empty. Run by the lead (whole suite): `95 passed in 0.11s`. The builder noted one thing: with `--draft-only`, `main()` now also builds the rows (and discards them) where before it returned first.
- **Reviewer verdict:** PASS, first round, nothing blocking. All 14 judging points met; its own run gave `95 passed`; `git status` was clean after the review. It confirmed the code diff only moves code. Two other findings, neither blocking:
  1. Season order in `more` can come out of date order: when the two or more newest seasons are all Portugal-only and an older one is not, the swap puts the middle season ahead of the newest (seasons A newest pt, B pt, C not pt give main C and `more` [B, A]). This was already so before the slice; the code was moved unchanged.
  2. With `--draft-only`, `main()` now builds the full rows and throws them away. Wasted work only; the lead's draft-mode run on real data matched.
- **Checked by the lead, not the reviewer:**
  - No change on real data: the new step 5, run on the same scratch copy of the real 7 December inputs, gave 684 rows, and `dataset.json` and `dataset_draft.json` are byte-for-byte identical to the baseline (`cmp` reports no difference; same sha256, `cb102cbe…` and `773966c9…`).
  - Draft mode, as the Monday run uses it first (only `catalogue.json` and `subtitles.json` present, `--draft-only`): ran without error on the real inputs, wrote only `dataset_draft.json` (778 programs), identical to the baseline draft. This covers the builder's note above.
  - After running the suite, `git status` showed no tracked file changed by the run and nothing new under `pipeline/data` or `pipeline/site`.
- **Issues opened:** #80 (bug, later: other seasons can be listed out of date order) and #81 (chore, later: draft mode builds rows it throws away).
- **Merged as:** e884be4 on 2026-12-12. The suite was run once more before and after the merge: `95 passed`.
