# Brief 1-05: GitHub runs the tests before it publishes

**Stage:** 1, a safety net (SPEC.md)
**Status:** merged
**Branch:** slice/1-05-tests-before-publishing

## Goal
The GitHub workflow that publishes the site (`.github/workflows/site.yml`) renders the page and publishes it without running the tests. After this slice, the job that renders the page first installs the test tooling and runs the whole test suite. If any test fails, that job fails before the page is rendered, so nothing is published and the live site keeps the last good list. Jim is told through the existing "Weekly rebuild FAILED" issue.

## Facts
From SPEC.md, Stage 1:
> - GitHub runs the test suite before it publishes, and a failing test stops the publish (#10).

> 4. On GitHub, a deliberately failing test stops the publish. The lead checks this on a throwaway branch, not on the live site.

From SPEC.md, "Rules for every stage":
> - **Tests never contact RTP or the translation service.** They run on saved sample data only (the September snapshot in `pipeline/snapshot/` and small made-up files).
> - **Tests never change the real data files** in `pipeline/data/` or the published page in `pipeline/site/`.
> - **Helpers never touch the real Monday job on Jim's Mac, the Keychain, or GitHub settings.** Those steps are done by the lead or by Jim.

How tests are run: from inside `pipeline/`, `.venv/bin/python -m pytest` locally and `python -m pytest` on GitHub. `pipeline/requirements-dev.txt` holds `-r requirements.txt` and `pytest>=8`; `pipeline/requirements.txt` holds what the pipeline itself needs (including `requests`). `pipeline/tests/conftest.py` already sets `RTP_OFFLINE=1` and removes `ANTHROPIC_API_KEY` for every test. The lead has checked that the suite passes on a fresh clone of the repository (`154 passed`), so it needs no file that git ignores.

### `.github/workflows/site.yml` today
- Triggers (`on:`): a push to `main` that touches `pipeline/data/**`; a Wednesday schedule; `workflow_dispatch` with input `mode` (`publish` or `classify`) and `recheck_unsure`.
- Top level: `env: SITE_URL`, `permissions`, `concurrency`.
- Jobs: `render`, `classify`, `stale-check`, `notify-failure`, `deploy`.
- Job `render` (runs for a "Weekly rebuild of the list (" push, or a dispatch with mode `publish`; `defaults.run.working-directory: pipeline`). Its steps, in order:
  1. `uses: actions/checkout@v4` (with `fetch-depth: 2`)
  2. `uses: actions/setup-python@v5` (Python 3.12)
  3. `run: pip install requests`
  4. `name: Render the committed list`, whose `run` holds `python step07_render.py --out ../_site/index.html --csv ../_site/rtp-play-legendado.csv` and `cp ../og.png ../_site/`
  5. `uses: actions/upload-pages-artifact@v3`
  6. `name: Compare with the previous list` (push only)
  7. `name: Check translations` (push only)
  8. `name: Open a review issue for added and removed titles` (push only, `continue-on-error: true`)
- Job `deploy`: `needs: [render]`, `if: needs.render.result == 'success'`, uses `actions/deploy-pages@v4`. So when `render` fails, nothing is published.
- Job `notify-failure`: `needs: [render, deploy]`, `if: failure()`. It opens or comments on a "Weekly rebuild FAILED" issue assigned to Jim.

### What this slice changes
In job `render` only:
- Step 3 becomes `pip install -r requirements-dev.txt` (which also installs `requests`, through `requirements.txt`).
- A new step, named `Run the tests`, with `run: python -m pytest`, placed after the install step and before "Render the committed list". It has no `if:` (it runs for a push and for a hand-run publish alike), no `continue-on-error`, and nothing that swallows a failure (no `|| true`).
- A short comment above the new step saying a failing test stops the publish, and one line in the header comment at the top of the file if the builder finds it helps.

`pipeline/README.md`, section "Tests": one added sentence saying GitHub runs the suite before it publishes and a failing test stops the publish.

### How the tests read the workflow
- The tests parse the file with PyYAML (`yaml.safe_load`). The test-writer adds `pyyaml` to `pipeline/requirements-dev.txt`; the lead has already installed it in the local `.venv`.
- Find the file from the test's own location, not the current folder: `Path(__file__).resolve().parents[2] / ".github" / "workflows" / "site.yml"`.
- PyYAML gotcha: it reads the top-level key `on` as the boolean `True`, not the text `"on"`.
- A step is "the test step" when its `run` text contains `python -m pytest`. A step is "the install step" when its `run` contains `pip install -r requirements-dev.txt`. Find the render step by its `run` containing `step07_render.py` and the upload step by its `uses` starting with `actions/upload-pages-artifact`, not by position, so the tests keep working if a step is added later.

## Files it may touch
### Tests (test-writer)
- pipeline/tests/test_workflow_gate.py (new)
- pipeline/requirements-dev.txt (add one line: `pyyaml`)
### Code (builder)
- .github/workflows/site.yml
- pipeline/README.md
### Read only (for reference)
- SPEC.md
- pipeline/tests/ (existing tests, for style)
- pipeline/pytest.ini, pipeline/requirements.txt

## Out of scope
- Running the tests on every push or pull request, or as a separate workflow or job.
- Any change to the jobs `classify`, `stale-check`, `notify-failure` or `deploy`, to the triggers, `env`, `permissions` or `concurrency`. (Removing `classify` is Stage 2.)
- The Mac's Monday job (`pipeline/tools/weekly_local.sh`): it does not run the tests in this slice.
- `.github/workflows/smoke.yml`.
- Pushing, running a workflow, or anything else on GitHub itself: the helpers work on local files only.

## How it will be judged
1. In `site.yml`, job `render` has exactly one step whose `run` contains `python -m pytest`.
2. In `render`, a step whose `run` contains `pip install -r requirements-dev.txt` comes before the test step, and no step's `run` is the bare `pip install requests` any more.
3. The test step comes after the `actions/setup-python` step, before the step that runs `step07_render.py`, and before the `actions/upload-pages-artifact` step.
4. The test step has no `if` key and no `continue-on-error` key, and its `run` text contains neither `|| true` nor `set +e`. The job `render` has no `continue-on-error` key.
5. The test step runs in `pipeline/`: the job keeps `defaults.run.working-directory: pipeline` and the step sets no other `working-directory`.
6. `pipeline/requirements-dev.txt` lists `pyyaml` (any version form), and still holds `-r requirements.txt` and a `pytest` line.
7. Unchanged behaviour (these tests may already pass before the code is written; the test-writer says so in the report): `deploy` has `needs` containing `render` and an `if` that requires `needs.render.result == 'success'`; `notify-failure` has `needs` containing both `render` and `deploy` and `if: failure()`; the render step still holds `python step07_render.py --out ../_site/index.html --csv ../_site/rtp-play-legendado.csv`; the workflow still has the five jobs `render`, `classify`, `stale-check`, `notify-failure`, `deploy`; the top-level `env` still has `SITE_URL` equal to `https://legendado.professorcdp.com`.
8. The tests only read the workflow file. No test writes under `.github`, `pipeline/data` or `pipeline/site`, and none contacts the network. The whole suite passes with `.venv/bin/python -m pytest`.
9. In the code (reviewer, from the diff): in `site.yml` the only changes are the install step, the new test step, and comments; every other line of the file is as it was at the starting commit. The test step passes no secret and sets no `env`.
10. `pipeline/README.md` says, in its "Tests" section, that GitHub runs the suite before publishing and that a failing test stops the publish. Nothing else in the README changes.

## Done or checked by the lead
- **Before the test-writer starts:** install `pyyaml` in `pipeline/.venv` (git ignores that folder). Evidence: `import yaml` works.
- **Fresh-copy check, after the code:** clone the branch into a scratch folder, install `requirements-dev.txt` into a new Python 3.12 environment there (the version GitHub uses) and run `python -m pytest`. Evidence: the suite passes.
- **The deliberately failing test (SPEC Stage 1 exit, point 4), after the reviewer passes and before the merge.** The lead does this, not a helper:
  1. Note the live site's "captions checked" text and the newest Pages deployment.
  2. From the slice branch, make a throwaway branch `check/1-05-failing-test` holding one extra test file whose only test always fails. That file exists only on the throwaway branch and is never merged.
  3. Push the throwaway branch and run the workflow on it by hand in `publish` mode (`gh workflow run site.yml --ref check/1-05-failing-test -f mode=publish`).
  4. Expected: the `render` job fails at "Run the tests", with the run's log showing 1 failed and every real test passed (which also shows the suite passes on GitHub's own machines); the steps "Render the committed list" and the upload are skipped; the `deploy` job is skipped; `notify-failure` opens a "Weekly rebuild FAILED" issue.
  5. Confirm the live site and the newest Pages deployment are unchanged.
  6. Close the "Weekly rebuild FAILED" issue with a comment saying it was this check, and delete the throwaway branch on GitHub and locally.
  - Safety: GitHub's `github-pages` environment only accepts deployments from `main` (checked by the lead on 2026-12-15), so even if the test step did not stop the job, a run on the throwaway branch could not publish.
- After the code: run the suite, then `git status`. Evidence: no tracked file changed by the run.

**Blocks this slice:** any point above not met; a failing, fake or weakened test; a file changed outside the lists above; a security, privacy or data-loss risk; a secret in the code.

## Rework
Filled in by the lead only if the reviewer blocked the slice: the blocking items, and who fixes each.

## Record
Filled in by the lead as each step finishes, and committed each time, not at the end.
- **Started from commit:** fc110cf
- **Before the test-writer started (lead, 2026-12-15):** the suite on a fresh clone of main gave `154 passed`; `pyyaml` installed in `pipeline/.venv`; GitHub's `github-pages` environment allows deployments from `main` only. Issues #74 and #82 (rebuild reviews) were still open; Jim was reminded not to run the review chat until this slice is merged.
- **Tests commit:** 13a9185. The test-writer wrote 20 tests in the one new file and added `pyyaml` to pipeline/requirements-dev.txt; `git status` showed only those two files. Run by the lead (whole suite): `13 failed, 161 passed` (the 161 are the 154 earlier tests plus 7 new).
  - 12 failures are "no matching step": `render` has no `python -m pytest` step and no `pip install -r requirements-dev.txt` step yet. The 13th fails because the bare `pip install requests` step is still there.
  - 7 new tests pass already: the five unchanged-behaviour tests of point 7, the requirements-dev.txt test (the test-writer added `pyyaml` itself, as the brief says), and the guard that the `render` job has no `continue-on-error`.
  - No test for point 8 (lead check), the diff part of point 9 (reviewer) or point 10 (README wording, reviewer).
- **Code commit:** c18a654. The builder changed only .github/workflows/site.yml (the install step is now `pip install -r requirements-dev.txt`; a new step "Run the tests" with `run: python -m pytest` and a two-line comment, between the install and "Render the committed list") and pipeline/README.md (one sentence in "Tests"). `git diff 13a9185 -- pipeline/tests pipeline/requirements-dev.txt` is empty. Run by the lead (whole suite): `174 passed in 0.66s`; `git status` afterwards showed no file changed by the run.
- **Fresh-copy check (lead, 2026-12-15):** a fresh clone of the branch, a new Python 3.12 environment with only `pip install -r requirements-dev.txt`, then `python -m pytest`: 174 passed, and the clone's `git status` stayed clean.
- **Reviewer verdict:** PASS, first round, nothing blocking and no other findings. All 10 judging points met; its own run gave `174 passed`; `git status` was clean after the review. It left the fresh-copy run and the deliberately failing test on GitHub to the lead, as the brief says.
- **Checked by the lead, not the reviewer:**
  - **The deliberately failing test on GitHub (2026-12-15, SPEC Stage 1 exit point 4).** Before: the live site said "captions checked 14 Dec 2026" and the newest Pages deployment was 8540661849 (commit 1d5e239, 14 December). The lead pushed a throwaway branch `check/1-05-failing-test` (the slice branch plus one test file whose only test always fails) and ran the workflow on it by hand in `publish` mode: run 49476337541.
    - Job `render`: failed at "Run the tests". The log's last line: `1 failed, 174 passed in 0.71s`, the one failure being the deliberate test. So all 174 real tests pass on GitHub's own machine (Python 3.12).
    - "Render the committed list", the Pages upload and every later step of `render`: skipped. Job `deploy`: skipped.
    - Job `notify-failure`: opened issue #87 "Weekly rebuild FAILED (2026-12-15)", assigned to Jim, as it would for a real failure.
    - After: the live site still said "captions checked 14 Dec 2026" and the newest Pages deployment was still 8540661849.
    - Clean-up: #87 closed with a comment saying it was this check; the throwaway branch deleted from GitHub; its local copy lived only in a scratch folder, now removed. The failing test file was never on the slice branch or main.
  - After running the suite, `git status` showed no tracked file changed by it.
- **Issues opened:** none from the review. #87 was opened by the workflow during the lead's check and closed as part of it. #10 closed by this slice (its last part).
- **Merged as:** 36d12a4 on 2026-12-15. The suite was run once more before and after the merge: `174 passed`.
