# Brief 1-01: test tooling and an offline switch

**Stage:** 1, a safety net (SPEC.md)
**Status:** merged
**Branch:** slice/1-01-test-tooling

## Goal
The project gets its first automated tests, run by one command. The pipeline's shared download function can be switched to "offline", in which case it refuses to contact RTP, and the test suite always runs with that switch on. The September snapshot can be loaded by one function, ready for later slices.

## Facts
From SPEC.md, "Rules for every stage":
> - **Tests never contact RTP or the translation service.** They run on saved sample data only (the September snapshot in `pipeline/snapshot/` and small made-up files).
> - **Tests never change the real data files** in `pipeline/data/` or the published page in `pipeline/site/`.
> - **The whole test suite is one command**, and it must pass before anything is merged.

From SPEC.md, Stage 1 exit:
> 1. One command runs the suite, with no network, and it passes.

About the project:
- All Python code is in `pipeline/` and is run from inside that folder (`cd pipeline`, then `python step07_render.py` and so on). Modules import each other flatly: `from common import fetch`.
- There are no tests yet. This slice creates `pipeline/tests/`.
- A virtual environment already exists at `pipeline/.venv` (ignored by git) with `requests` and `pytest` installed. Run Python as `.venv/bin/python` from inside `pipeline/`. The code must work on Python 3.12 (GitHub) and 3.13 (this Mac).
- **The one command** for the suite is, from inside `pipeline/`: `.venv/bin/python -m pytest` (on GitHub: `python -m pytest`). No extra arguments. `pipeline/pytest.ini` makes that work: it sets `testpaths = tests` and `pythonpath = .` so tests can `import common`.
- `pipeline/common.py` holds `fetch(url, *, binary=False, use_cache=True)`. Every request to RTP in every step goes through it. Today it: turns a path like `/play/x` into `https://www.rtp.pt/play/x` (`BASE + url`); returns a cached copy from `common.CACHE` if one is fresh; otherwise calls `session().get(url, timeout=TIMEOUT)` up to `RETRIES` times with `time.sleep` between tries; writes the body to the cache; returns text (or bytes when `binary=True`).
- `common.ROOT` is the `pipeline/` folder. `common.DATA` is `pipeline/data`. `common.load_json(name, default)` reads from `DATA` and returns the default when the file is missing.
- `pipeline/snapshot/dataset-2026-09-11.json` is the list as published in September 2026: a JSON list of 649 rows. Each row is an object with (among others) the keys `s` (section), `n` (title) and `u` (link).

What this slice adds (names are fixed, so tests and code agree):
- **`common.OfflineError`**: a new exception class, a subclass of `RuntimeError`.
- **Offline switch in `common.fetch`**: when the environment variable `RTP_OFFLINE` is exactly `"1"` at the moment `fetch` is called (read on each call, not when the module is imported), `fetch` raises `OfflineError` straight away. "Straight away" means: before looking at the cache (so even a fresh cached copy is not returned), without calling `session()`, without `time.sleep`, and without writing any file. The error message contains the full URL (after the `BASE +` step) and the text `RTP_OFFLINE`.
- When `RTP_OFFLINE` is unset, empty, or anything other than `"1"`, `fetch` behaves exactly as it does today.
- **`common.SNAPSHOT`**: a `Path`, equal to `ROOT / "snapshot"`.
- **`common.load_snapshot(name)`**: reads `SNAPSHOT / name` as UTF-8 JSON and returns it. Unlike `load_json` it has no default: a missing file raises `FileNotFoundError`.
- **`pipeline/tests/conftest.py`**: sets `os.environ["RTP_OFFLINE"] = "1"` and removes `ANTHROPIC_API_KEY` from `os.environ`, at import time, so both hold for the whole suite.
- **`pipeline/requirements-dev.txt`**: two lines, `-r requirements.txt` and `pytest>=8`.

How tests must be written in this project:
- Never a real network call. To test `fetch` with the switch off, replace `common.session` with a fake (pytest's `monkeypatch`) whose `get` returns a made-up response object (`status_code`, `content`, `raise_for_status()`), and replace `common.DELAY` with 0.
- Never write under `pipeline/data` or `pipeline/site`. Point `common.CACHE` (and `common.DATA` if needed) at pytest's `tmp_path` with `monkeypatch`.
- Change environment variables with `monkeypatch.setenv` / `monkeypatch.delenv`, so they are restored afterwards.

## Files it may touch
### Tests (test-writer)
- pipeline/tests/conftest.py (new)
- pipeline/tests/test_offline.py (new)
- pipeline/tests/test_snapshot.py (new)
- pipeline/pytest.ini (new)
- pipeline/requirements-dev.txt (new)
### Code (builder)
- pipeline/common.py
- pipeline/README.md (only to add a short "Tests" section: how to install `requirements-dev.txt` and the one command)
### Read only (for reference)
- SPEC.md
- pipeline/snapshot/dataset-2026-09-11.json
- pipeline/requirements.txt
- pipeline/.gitignore

## Out of scope
- Tests for step 5, step 7 or report_changes.py (later slices).
- Any change to a `step*.py` file, `run_all.py`, the tools or the workflows.
- Running the tests on GitHub (slice 1-05).
- Blocking the network at a lower level (sockets). The switch in `fetch` is enough for this slice.
- Any change to what `fetch` does when the switch is off.

## How it will be judged
1. With `RTP_OFFLINE=1`, `common.fetch("https://www.rtp.pt/play/")` raises `common.OfflineError`, and `OfflineError` is a subclass of `RuntimeError`.
2. With `RTP_OFFLINE=1`, `common.fetch("/play/p123/")` raises `OfflineError` whose message contains `https://www.rtp.pt/play/p123/` and `RTP_OFFLINE`.
3. With `RTP_OFFLINE=1`, `fetch` raises without calling `common.session`, without calling `time.sleep`, and without creating any file in `common.CACHE` (tested with fakes and a temporary cache folder).
4. With `RTP_OFFLINE=1`, `fetch` raises even when a fresh cached copy of that URL exists in `common.CACHE`.
5. The switch is read on each call: with the variable set after `common` was imported, `fetch` still raises; with it then removed, `fetch` no longer raises `OfflineError`.
6. With `RTP_OFFLINE` unset, and separately with it set to `"0"` and to `""`, `fetch` returns the fake session's body as text, and as bytes with `binary=True`, and writes it to the temporary cache. (This checks that today's behaviour is unchanged. Unlike every other test here, these may already pass before the code is written; the test-writer says so in the report.)
7. `common.load_snapshot("dataset-2026-09-11.json")` returns a list of exactly 649 rows, and every row has non-empty `s`, `n` and `u`.
8. `common.load_snapshot("no-such-file.json")` raises `FileNotFoundError`. `common.SNAPSHOT` equals `common.ROOT / "snapshot"`.
9. Inside the suite, with no environment change made by the test itself, `os.environ["RTP_OFFLINE"]` is `"1"`, `ANTHROPIC_API_KEY` is not in the environment, and `common.fetch("/play/")` raises `common.OfflineError`.
10. From inside `pipeline/`, `.venv/bin/python -m pytest` with no other arguments finds and runs every test in `pipeline/tests/`, and all pass once the code is written.
11. `pipeline/requirements-dev.txt` contains `-r requirements.txt` and `pytest>=8`. `pipeline/README.md` has a "Tests" section that gives the install line and the one command, and says the tests never contact RTP.
12. Running the suite leaves `git status` showing no change to any tracked file, and no new file under `pipeline/data` or `pipeline/site`.

## Done or checked by the lead
- Before the test-writer starts: create `pipeline/.venv` and install `requests` and `pytest` into it. Evidence: the output of `.venv/bin/python -m pytest --version`.
- After the code: run the suite, then `git status`. Evidence: no tracked file changed and nothing new under `pipeline/data` or `pipeline/site` (judging point 12).

**Blocks this slice:** any point above not met; a failing, fake or weakened test; a file changed outside the lists above; a security, privacy or data-loss risk; a secret in the code.

## Rework
Filled in by the lead only if the reviewer blocked the slice: the blocking items, and who fixes each.

## Record
Filled in by the lead as each step finishes, and committed each time, not at the end.
- **Started from commit:** 4432d75
- **Tests commit:** 72699e4. The test-writer wrote 16 tests in 5 new files; `git status` showed only those files. Run by the lead: `11 failed, 5 passed`.
  - 10 fail with `AttributeError: module 'common' has no attribute 'OfflineError'` / `'SNAPSHOT'` / `'load_snapshot'` (the code does not exist yet).
  - 1 fails because pipeline/README.md has no "Tests" section yet. It expects the exact phrase "never contact RTP".
  - 5 pass already, as expected: the three "switch off, behaviour unchanged" cases (judging point 6), and the two that check the test-writer's own files (conftest environment, requirements-dev.txt).
  - Points 10 and 12 have no test of their own; the lead checks them.
- **Code commit:** a5f69e7. The builder changed only pipeline/common.py and pipeline/README.md. `git diff 72699e4` over the test files is empty. Run by the lead: `16 passed in 0.08s`.
- **Reviewer verdict:** PASS, first round, nothing blocking. All 12 judging points met; its own run gave `16 passed`; `git status` was clean after the review. Two other findings, neither blocking:
  1. Importing `common` creates `pipeline/data/` and `pipeline/data/cache/` (common.py, `DATA.mkdir` / `CACHE.mkdir`), so on a fresh checkout just running the suite creates those empty, ignored folders. This was there before the slice.
  2. Judging point 6 is only partly covered on the text side: the text call in `test_switch_off_returns_text_bytes_and_fills_cache` uses `use_cache=False`, so only the bytes call checks that the cache is written.
- **Checked by the lead, not the reviewer:**
  - Environment: `pipeline/.venv` created before the test-writer started; `.venv/bin/python -m pytest --version` printed `pytest 9.2.0`.
  - Judging point 12: after running the suite, `git status` showed no tracked file changed by the run and no new file under `pipeline/data` or `pipeline/site` (the ignored `data/cache/`, `data/catalogue.json` and `site/` were all there before the slice).
- **Issues opened:** #78 (importing common creates the data folders) and #79 (test gap on caching a text response), both chore, priority: later.
- **Merged as:** 6741f4e on 2026-12-12. The suite was run once more before and after the merge: `16 passed`.
