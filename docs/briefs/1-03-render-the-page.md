# Brief 1-03: tests for step 7, which renders the page and the spreadsheet

**Stage:** 1, a safety net (SPEC.md)
**Status:** merged
**Branch:** slice/1-03-render-the-page

## Goal
Step 7 (the step that turns the list into the web page and the spreadsheet) is covered by tests that render the September snapshot: 649 rows, the right count in each section, and no template slot left unfilled. To make that possible, building the page and building the spreadsheet rows each move into a function that returns its result without reading the list from disk or writing any file. The page and spreadsheet produced from real data do not change by a single character.

## Facts
From SPEC.md, "Rules for every stage":
> - **Tests never contact RTP or the translation service.** They run on saved sample data only (the September snapshot in `pipeline/snapshot/` and small made-up files).
> - **Tests never change the real data files** in `pipeline/data/` or the published page in `pipeline/site/`.
> - **Already-shared links keep working**, and the page still makes no outside requests.

From SPEC.md, Stage 1 exit:
> 2. From the September snapshot the test shows 649 rows, the expected count in each section, the expected Portugal-only count, and a rendered page with no unfilled template slot.

How tests are run: from inside `pipeline/`, `.venv/bin/python -m pytest`. Existing tests are in `pipeline/tests/` (see `test_step05_main.py` for how a `main()` is tested with `common.DATA` pointed at `tmp_path` and `sys.argv` set by `monkeypatch`). Code must work on Python 3.12 and 3.13.

### The September snapshot
`common.load_snapshot("dataset-2026-09-11.json")` returns the list as published in September 2026: 649 rows. Count in each section:

| key | rows | key | rows | key | rows |
|---|---|---|---|---|---|
| series | 72 | docs | 227 | kids | 48 |
| film | 55 | nature | 64 | music | 29 |
| fun | 34 | mag | 36 | intl | 40 |
| lang | 7 | food | 3 | foreign | 32 |
| stage | 2 | | | | |

Every snapshot row has `s, n, u, d, dk, e, c, x, note, more, r, ok, ne, xe` (and some have `xs`). **No snapshot row has `pt`, `tag`, `fs`, `cov` or `grace`**: the snapshot is older than those fields. So rendered as it is, the snapshot has 0 Portugal-only rows and 0 new rows. Portugal-only counting is therefore tested on a copy of the snapshot in which the test itself sets `pt` to 1 on five rows (an assumption recorded in DECISIONS-FOR-JIM.md, 2026-12-14).

With `today` = 11 September 2026, the "updated in the last year" figure for the snapshot is 210: rows whose section is not `intl` or `foreign` and whose `dk` (a `YYYYMMDD` string) is `20250911` or later.

### Step 7 today (`pipeline/step07_render.py`)
`main()` does everything in one function:
1. Reads its options: `--out` (default `site/index.html`), `--csv` (default `site/rtp-play-legendado.csv`), `--site-url` (default: the `SITE_URL` environment variable, else `https://legendado.professorcdp.com`), `--checked-on` (e.g. `11 Sep 2026`), `--build-date` (`YYYY-MM-DD`).
2. Reads `dataset.json` with `common.load_json` (from `common.DATA`); with none, stops with `SystemExit("run steps 1-6 first")`.
3. Works out `checked_on` and `checked_n`:
   - if `subtitles.json` exists in `common.DATA` and is not empty: `checked_on` is `--checked-on` or today as `DD Mon YYYY`, `checked_n` is the number of entries, and both are saved to `build_info.json` with `common.save_json`;
   - otherwise: from `build_info.json` if present, else `--checked-on` / `"11 Sep 2026"` and `6268`. Nothing is saved.
4. `built` is `--build-date`, or else the date in `checked_on`. `today` is `date.today()`.
5. Builds the page: stats band, section chips, one `<section>` per non-empty section in `SECTIONS` order with one `<article class="row" …>` per row (`row_html`), fills the `{{…}}` slots of `templates/page_body.html`, embeds the fonts named `{{FONT:file}}` in `templates/page_head.html`, and prepends `HEAD_META` filled with the site address and the row count.
   - Stops with `SystemExit("rows in an unknown section: …")` if a row's `s` is not in `SECTIONS`.
   - Stops with `SystemExit("template slots left unfilled: …")` if any `{{NAME}}` (capital letters and underscores) is left in the body.
6. Writes the page to `--out`; writes a `CNAME` file (the host name and a newline) next to it unless the host ends in `.github.io`; writes the spreadsheet to `--csv` (a header row, then one row per list row, ordered by `SECTIONS` order); logs what it wrote.

Things in the page a test can look for (all true today):
- Each row: `<article class="row" data-blocked="1" …>` for a Portugal-only row (`pt` true), `data-blocked="0"` otherwise; `data-new="1"` for a new row.
- Each section: `<section id="<anchor>" data-key="<key>" data-total="<count>">`.
- Chips: `<a class="chip active" href="#all" data-sec="">All<b>649</b></a>` first; per section `<a class="chip" href="#<anchor>" data-sec="<anchor>" data-key="<key>">Title<b>count</b></a>`; a `New this week` chip (`data-sec="new"`) only when at least one row is new.
- Stats: `<div class="stat"><b>6,268</b><span>TV programs checked</span></div>`, `<b>649</b><span>programs listed</span><small>649 with captions this week · 0 recently captioned</small>`, `<b>0</b><span>Portugal-only license</span>`, `<b>210</b><span>updated in the last year</span>`.
- A Portugal-only row also carries `<span class="flag">Portugal-only license</span>`.
- Head: `<link rel="canonical" href="<site>/">`; `og:description` starts with `<row count> programs on RTP Play`.
- A row is new when it has `fs` (a `YYYY-MM-DD` date) fewer than 7 days before `built`.
- The spreadsheet header is exactly: `Section, Program, English title, Episodes, Latest episode, Portugal-only license, Note, Description (PT), Description (EN), Link, Recent episodes captioned, First seen`. The Section cell uses `CSV_LABELS`. Episodes is `film` for a film, `special` when `e` is 0, `12+` when `e` is 12 or more, otherwise the number. Portugal-only license is `yes` or `no`.
- `step07_render.ROOT` (imported from `common`) is where `main()` finds `templates/`. A test can point `step07_render.ROOT` at a temporary folder holding a copy of `pipeline/templates/` with one changed file.

### What this slice adds (names are fixed, so tests and code agree)
- **`step07_render.build_page(rows, *, site_url, checked_on, checked_n, today, built)`**: returns the whole page as one string (what `main()` writes to `--out` today). `today` and `built` are `datetime.date` values; `checked_on` is text like `11 Sep 2026`; `checked_n` is a whole number. It holds step 5 above, unchanged, including both `SystemExit` stops. It reads only the template files, writes nothing, and never calls `date.today()`.
- **`step07_render.csv_table(rows)`**: returns a list of lists, the header row first, then one list per row, with exactly the values `main()` hands to the CSV writer today, in the same order.
- **`main()`** keeps steps 1 to 4 and 6, and calls `build_page` and `csv_table`. What it reads, writes and logs, and when it stops, stays exactly as today.
- `row_html`, `eps_label`, `coverage_label`, `grace_label`, `is_new`, `esc`, `SECTIONS`, `CSV_LABELS` and `HEAD_META` stay as they are.

## Files it may touch
### Tests (test-writer)
- pipeline/tests/test_step07_page.py (new)
- pipeline/tests/test_step07_csv.py (new)
- pipeline/tests/test_step07_main.py (new)
### Code (builder)
- pipeline/step07_render.py
### Read only (for reference)
- SPEC.md
- pipeline/common.py
- pipeline/templates/page_body.html, pipeline/templates/page_head.html
- pipeline/snapshot/dataset-2026-09-11.json
- pipeline/tests/ (existing tests, for style)

## Out of scope
- Any change to what the page or the spreadsheet contains. This slice moves code; it does not change behaviour. If something looks wrong, report it; do not fix it.
- The `6268` and `"11 Sep 2026"` fallbacks and the default site address: they stay exactly as they are (issues #11 and #28, Stage 3).
- The templates, the fonts, any other `step*.py` file, `common.py`, the workflows.
- Testing the page's JavaScript in a browser.

## How it will be judged
In points 1 to 10, "the snapshot page" means `build_page(common.load_snapshot("dataset-2026-09-11.json"), site_url="https://example.test", checked_on="11 Sep 2026", checked_n=6268, today=date(2026, 9, 11), built=date(2026, 9, 11))`.
1. The snapshot page is a string that starts with `<!DOCTYPE html>` and contains exactly 649 `<article class="row"`.
2. The snapshot page has exactly 13 `<section … data-key=…>` elements, in `SECTIONS` order, and each `data-total` equals the count in the table above. The All chip shows 649 and each section chip shows its section's count.
3. The snapshot page has no unfilled slot: no `{{NAME}}` of capital letters and underscores, and no `{{FONT:`. With `step07_render.ROOT` pointed at a copy of the templates whose `page_body.html` has an extra `{{BOGUS_SLOT}}`, `build_page` stops with `SystemExit` and the message names `BOGUS_SLOT`.
4. The snapshot page's stats show `6,268` TV programs checked, `649` programs listed with `649 with captions this week · 0 recently captioned`, `0` Portugal-only, and `210` updated in the last year. With `today=date(2030, 1, 1)` the last figure is `0`.
5. Portugal-only: with `pt` set to 1 on five snapshot rows (copies; the loaded snapshot list is not changed for other tests), the page has exactly five `data-blocked="1"` and 644 `data-blocked="0"`, the stat shows `5`, and exactly five rows carry `<span class="flag">Portugal-only license</span>`. The unchanged snapshot page has none.
6. Site address: the page has `<link rel="canonical" href="https://example.test/">`; with `site_url="https://example.test/"` (trailing slash) the result is the same page. The `og:description` contains `649 programs`.
7. No outside requests: the snapshot page contains no `<script src=`, no `rel="stylesheet"`, no `@import`, no `url(http` and no `<img`.
8. A row whose `s` is not a known section makes `build_page` stop with `SystemExit`, and the message contains that row's title. With all `food` rows removed, the page has 12 sections and no `data-key="food"`.
9. New this week: the snapshot page has no `data-sec="new"` chip and no `data-new="1"`. With `fs` set to `2026-09-08` on two rows and `2026-09-04` on one, and `built=date(2026, 9, 11)`, the page has a `New this week` chip showing `2` and exactly two `data-new="1"`.
10. `build_page` is repeatable and touches nothing: two calls with the same arguments return identical strings; with `common.DATA` pointed at an empty temporary folder it works and the folder stays empty; and it gives the same result when `date.today` would be different (the test passes two different `today` values and sees the `{{YEAR}}` text change to match, e.g. `2031` appears only for `today=date(2031, 1, 1)`).
11. `csv_table(snapshot)` returns 650 lists of 12 cells each; the first is exactly the header above; the Section cells, counted, match the table above through `CSV_LABELS`; rows come in `SECTIONS` order; every Portugal-only cell is `no`; and with `pt` set on five rows, five are `yes`.
12. `csv_table` on made-up rows: Episodes is `film` for a film, `special` for `e` 0, `12+` for `e` 12, `11` for `e` 11; a row with `cov` `[9, 10]` gives `9/10`; `fs` appears in the last cell; a row with `tag` and `grace` (`2026-10-15`) gives the Note `"<tag>; captions last confirmed 15 Oct"`.
13. `main()` with `common.DATA` pointed at a temporary folder holding the snapshot as `dataset.json` (no `subtitles.json`, no `build_info.json`), and `--out`, `--csv` in a temporary folder, `--site-url https://example.test --checked-on "11 Sep 2026"`: the page file equals `build_page(rows, site_url="https://example.test", checked_on="11 Sep 2026", checked_n=6268, today=date.today(), built=date(2026, 9, 11))`; the CSV file, read back with `csv.reader`, equals `csv_table(rows)` with every cell as text; a `CNAME` file holds `example.test` and a newline; no `build_info.json` is written.
14. `main()` with `--site-url https://someone.github.io/x` writes no `CNAME`. With a `subtitles.json` of three entries and `--checked-on "11 Sep 2026"`, it writes `build_info.json` (in the temporary data folder) with `checked_on` `11 Sep 2026` and `checked_n` 3, and the page shows `<b>3</b><span>TV programs checked</span>`. With `--build-date 2026-09-20`, a row with `fs` `2026-09-15` is new.
15. `main()` with no `dataset.json` stops with `SystemExit`. (This one may already pass before the code is written; the test-writer says so in the report.)
16. No test writes under `pipeline/data` or `pipeline/site`; the whole suite passes with `.venv/bin/python -m pytest`.
17. In the code: `main()` calls `build_page` and `csv_table`; page and spreadsheet logic is not duplicated; `build_page` does not call `date.today()`, `load_json` or `save_json`; the helpers named under "stay as they are" are unchanged.

## Done or checked by the lead
- **No change on real data.** Before the builder starts, the lead renders, into a scratch folder, (a) the real list committed on 14 December (692 rows, with its `build_info.json`) and (b) the September snapshot, and keeps the page, the spreadsheet and the `CNAME` of each. After the code, the lead renders both again the same day. Evidence: all six files byte-for-byte identical.
- After the code: run the suite, then `git status`. Evidence: no tracked file changed by the run and nothing new under `pipeline/data` or `pipeline/site`.

**Blocks this slice:** any point above not met; a failing, fake or weakened test; a file changed outside the lists above; a security, privacy or data-loss risk; a secret in the code.

## Rework
Filled in by the lead only if the reviewer blocked the slice: the blocking items, and who fixes each.

## Record
Filled in by the lead as each step finishes, and committed each time, not at the end.
- **Started from commit:** 62c2038
- **Baseline for the lead's check (taken 2026-12-14, before the test-writer started):** today's step 7 rendered into a scratch folder. Real list: 692 rows, page 838,573 bytes (sha256 `77759a6931f3d00e…`), spreadsheet `d7eae3e1ca42c7c7…`, CNAME `7613e288f602b55b…`. Snapshot (`--checked-on "11 Sep 2026" --site-url https://example.test`): 649 rows, page 748,152 bytes (`64cdc137ca5e7628…`), spreadsheet `efea457d8014b0ed…`, CNAME `b72803918dcfd524…`.
- **Tests commit:** 575d79f. The test-writer wrote 45 tests in the 3 new files; `git status` showed only those files. Run by the lead (whole suite): `24 failed, 101 passed, 15 errors` (the 101 are the 95 earlier tests plus 6 new).
  - All 24 failures and 15 errors are `AttributeError: module 'step07_render' has no attribute 'build_page'` or `'csv_table'` (the functions do not exist yet). The 15 errors come from one shared fixture that builds the snapshot page.
  - 6 new tests pass already. All six call `main()` only and guard behaviour the slice must not change (no CNAME for a github.io address, build_info saved with subtitles.json, saved build_info used without it, `--build-date`, new counted from the checked-on date, no dataset stops). Point 15 is one of them, as the brief allowed; the other five are extra guards on `main()`.
  - No test for points 16 and 17 (lead and reviewer checks).
  - Notes from the test-writer: the csv tests accept the Episodes cell as a number or as text (today it is a number); the brief's `--build-date` example in point 14 would count as new even without the option, because a first-seen date in the future gives a negative number of days in `is_new`, so it added a stricter test.
  - Checked by the lead against the baseline snapshot page: it contains no `data-blocked="1"`, `data-new="1"`, `data-sec="new"`, `@import` or Portugal-only flag, so the counts in points 5, 7 and 9 are not thrown off by the page's own script or styles.
- **Code commit:** aeb0ce2. The builder changed only pipeline/step07_render.py. `git diff 575d79f -- pipeline/tests` is empty. Run by the lead (whole suite): `140 passed in 0.48s`. The builder noted one thing: `main()` still counts the new rows itself for its log line, and `build_page` counts them again for the chip (a one-line sum each).
- **Reviewer verdict:** PASS, first round, nothing blocking. All 17 judging points met; its own run gave `140 passed`; `git status` was clean after the review. It confirmed the moved code is a straight move (the only edit is `args.site_url` becoming `site_url`). Two other findings, neither blocking:
  1. `main()` counts the new rows for its log line and `build_page` counts them again for the chip; the two could drift apart if `is_new` ever takes more inputs.
  2. The point-13 test calls `date.today()` after `main()` has used it, so a run that crosses midnight on 31 December would fail once.
- **Checked by the lead, not the reviewer:**
  - No change on real data (2026-12-14, the same day as the baseline): the new step 7 rendered the real 14 December list (692 rows, 838,573 bytes, "8 new since 2026-12-08") and the September snapshot into a scratch folder. All six files (page, spreadsheet and CNAME for each) are byte-for-byte identical to the baseline (`cmp` reports no difference).
  - The scratch data folders held only their input files afterwards (no `build_info.json` written for the snapshot).
  - After running the suite, `git status` showed no tracked file changed by the run and nothing new under `pipeline/data` or `pipeline/site`.
- **Issues opened:** #83 (chore, later: new rows counted twice), #84 (chore, later: test could fail once at new year), #85 (bug, later: a first-seen date in the future counts as new; noticed by the test-writer).
- **Merged as:** c0743c4 on 2026-12-14. The suite was run once more before and after the merge: `140 passed`.
