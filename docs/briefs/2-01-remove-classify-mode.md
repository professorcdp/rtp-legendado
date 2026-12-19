# Brief 2-01: the classify mode is removed from GitHub

**Stage:** 2, a sturdier Monday run (SPEC.md)
**Status:** merged
**Branch:** slice/2-01-remove-classify-mode

## Goal
The GitHub workflow that publishes the site (`.github/workflows/site.yml`) has a second, hand-run mode called "classify" that can no longer work, because RTP shows GitHub's machines a bot-check page. After this slice that mode is gone: the workflow has no `classify` job, a hand-run always means "re-render the last list and publish it", the workflow uses no stored API key, and it may no longer write to the repository.

## Facts
From SPEC.md, Stage 2:
> - The classify mode on GitHub can no longer work. Remove it (#77, decision 0012).

> 3. The classify mode is gone from GitHub.

From SPEC.md, "Rules for every stage":
> - **Tests never contact RTP or the translation service.** They run on saved sample data only (the September snapshot in `pipeline/snapshot/` and small made-up files).
> - **Tests never change the real data files** in `pipeline/data/` or the published page in `pipeline/site/`.
> - **Helpers never touch the real Monday job on Jim's Mac**, the Keychain, or GitHub settings. Those steps are done by the lead or by Jim.

From docs/decisions/0012-classify-mode-removed-from-github.md:
> Remove the classify mode from the GitHub workflow (Jim, 2026-12-12). It is not moved to the Mac.

> - `step05d_classify.py` itself stays in the repository; other code imports from it. It can still be run by hand on the Mac.

How tests are run: from inside `pipeline/`, `.venv/bin/python -m pytest`. The suite is 174 tests and passes at the starting commit. `pipeline/tests/conftest.py` already sets `RTP_OFFLINE=1` and removes `ANTHROPIC_API_KEY` for every test.

### `.github/workflows/site.yml` today (the parts this slice is about)
- Header comment at the top lists four uses; the last is two lines: `run by hand, "classify"  - AI suggestions posted on issue #58 (fetches RTP program pages, which may meet the bot check)`.
- `on.workflow_dispatch.inputs` has two inputs: `mode` (a choice, options `[publish, classify]`, default `publish`) and `recheck_unsure` (a boolean, "classify mode only").
- `permissions`: `contents: write     # commit (classify mode)`, `issues: write`, `pages: write`, `id-token: write`.
- Job `render` has this `if`:
  ```
  (github.event_name == 'push' && startsWith(github.event.head_commit.message, 'Weekly rebuild of the list ('))
  || (github.event_name == 'workflow_dispatch' && inputs.mode == 'publish')
  ```
- Job `classify` (`if: github.event_name == 'workflow_dispatch' && inputs.mode == 'classify'`), with a five-line comment above it starting `# One-off / on-demand: AI suggestions`. It is the only place in the file that mentions `secrets.ANTHROPIC_API_KEY`, `step05d_classify.py`, `inputs.recheck_unsure`, and the only job that commits and pushes (`git push`).
- The other jobs are `stale-check`, `notify-failure` and `deploy`. None of them, and nothing in `render`, writes to the repository: they check the code out, open or comment on issues (`issues: write`), and publish (`pages: write`, `id-token: write`).

### What this slice changes, in `site.yml` only
1. The whole `classify` job is deleted, with the comment block above it.
2. `on.workflow_dispatch` keeps existing (the workflow can still be run by hand) but has **no inputs**: both `mode` and `recheck_unsure` are deleted. Write it as a bare `workflow_dispatch:` key.
3. Because there is no `mode` any more, `render`'s `if` becomes:
   ```
   (github.event_name == 'push' && startsWith(github.event.head_commit.message, 'Weekly rebuild of the list ('))
   || github.event_name == 'workflow_dispatch'
   ```
   The push half is unchanged.
4. `permissions.contents` becomes `read`, with a comment that fits (for example `# check out the code`). The other three permissions are unchanged.
5. The header comment: the two "classify" lines are deleted, and the hand-run line no longer calls it a `"publish"` mode (for example `run by hand               - re-render the last committed list and publish it`).
6. After the change the file contains none of these, anywhere, comments included (case-insensitive for the first): `classify`, `ANTHROPIC_API_KEY`, `recheck_unsure`, `inputs.`, `secrets.`.

Every other line of the file stays exactly as it is.

### How the tests read the workflow
- `pipeline/tests/test_workflow_gate.py` already tests this file. It parses it with PyYAML (`yaml.safe_load`) and finds it with `Path(__file__).resolve().parents[2] / ".github" / "workflows" / "site.yml"`. New tests do the same.
- PyYAML gotcha: it reads the top-level key `on` as the boolean `True`, not the text `"on"`. So the triggers are `workflow[True]`.
- PyYAML reads a bare `workflow_dispatch:` as `None`. A test must accept `None` or an empty mapping, or a mapping with no `inputs` key (or an empty one), as "no inputs". What it must check is that the key `workflow_dispatch` is present and that there are no inputs.
- Point 6 above is checked on the file's raw text, not the parsed YAML, so comments count.
- One existing test must change, because it asserts the old job list: `test_the_workflow_still_has_its_five_jobs` in `test_workflow_gate.py` asserts the jobs are `{"render", "classify", "stale-check", "notify-failure", "deploy"}`. The test-writer changes it to assert the four jobs `{"render", "stale-check", "notify-failure", "deploy"}` and renames it to match. That is the **only** change allowed to that file's existing tests; no other existing test is edited, weakened or removed.

## Files it may touch
### Tests (test-writer)
- pipeline/tests/test_workflow_classify_removed.py (new)
- pipeline/tests/test_workflow_gate.py (only the one test named above: its expected job set and its name)
### Code (builder)
- .github/workflows/site.yml
### Read only (for reference)
- SPEC.md
- docs/decisions/0012-classify-mode-removed-from-github.md
- pipeline/tests/ (existing tests, for style)
- pipeline/step05d_classify.py

## Out of scope
- `pipeline/step05d_classify.py`, `pipeline/run_all.py`, `pipeline/data/classify.json` and anything else under `pipeline/` outside the two test files: the classify step itself stays and still runs in the Mac's Monday rebuild.
- `pipeline/tools/weekly_local.sh` and the launchd plist (later Stage 2 slices).
- README.md and pipeline/README.md. (pipeline/README.md's "Scheduled rebuilds" section is out of date in several ways; that is a separate issue.)
- `.github/workflows/smoke.yml`.
- Any change to `render`'s steps, or to `stale-check`, `notify-failure`, `deploy`, `env`, `concurrency`, the `push` and `schedule` triggers.
- Deleting the `ANTHROPIC_API_KEY` secret stored on GitHub, pushing, running a workflow, or anything else on GitHub itself: helpers work on local files only.

## How it will be judged
1. The workflow's jobs are exactly `render`, `stale-check`, `notify-failure`, `deploy`.
2. The trigger `workflow_dispatch` is still present and has no inputs. The `push` trigger (branch `main`, paths `pipeline/data/**`) and the `schedule` trigger (cron `17 12 * * 3`) are unchanged.
3. `render`'s `if` still contains `github.event_name == 'push' && startsWith(github.event.head_commit.message, 'Weekly rebuild of the list (')`, contains `github.event_name == 'workflow_dispatch'`, and does not contain `inputs`.
4. `permissions` is exactly `contents: read`, `issues: write`, `pages: write`, `id-token: write`. No job sets its own `permissions`.
5. The raw text of `site.yml` contains none of: `classify` (in any letter case), `ANTHROPIC_API_KEY`, `recheck_unsure`, `inputs.`, `secrets.`.
6. No step in any job has a `run` containing `git push` or `git commit`.
7. The existing job-list test in `test_workflow_gate.py` now expects the four jobs; `git diff` of that file against the starting commit shows only that test's name and its expected set changed.
8. Unchanged behaviour (these tests may already pass before the code is written; the test-writer says so in the report): every other test in `test_workflow_gate.py` still passes untouched; `pipeline/step05d_classify.py` still exists.
9. The tests only read files. No test writes under `.github`, `pipeline/data` or `pipeline/site`, and none contacts the network. The whole suite passes with `.venv/bin/python -m pytest`.
10. In the code (reviewer, from the diff against the starting commit): in `site.yml` the only changes are the five listed under "What this slice changes"; every other line is as it was. No file outside "Files it may touch" changed.

## Done or checked by the lead
- **After the code:** run the suite, then `git status`. Evidence: the suite passes and no tracked file was changed by the run.
- **A hand-run on GitHub from the slice branch, after the reviewer passes and before the merge.** It shows the edited workflow is valid, that a hand-run with no inputs starts `render`, and that `render` works with `contents: read`. The lead does this, not a helper:
  1. Note the live site's "captions checked" text and the newest Pages deployment.
  2. Push the slice branch and run the workflow on it by hand, with no inputs (`gh workflow run site.yml --ref slice/2-01-remove-classify-mode`).
  3. Expected: job `render` succeeds (checkout, tests, render, upload); there is no `classify` job in the run; job `deploy` is refused, because GitHub's `github-pages` environment accepts deployments from `main` only (checked by the lead on 2026-12-15), so nothing is published; `notify-failure` therefore opens a "Weekly rebuild FAILED" issue.
  4. Confirm the live site and the newest Pages deployment are unchanged.
  5. Close that issue with a comment saying it was this check. Delete the slice branch from GitHub after the merge.
- **After the merge and push:** `gh workflow view site.yml` on main no longer offers a classify mode.
- **The stored key (Jim's OK needed):** delete the `ANTHROPIC_API_KEY` secret from the repository's GitHub settings (`gh secret delete ANTHROPIC_API_KEY`), once this slice is merged and Jim has said yes. Evidence: `gh secret list` no longer shows it. This is not needed for the merge.

**Blocks this slice:** any point above not met; a failing, fake or weakened test; a file changed outside the lists above; a security, privacy or data-loss risk; a secret in the code.

## Rework
Filled in by the lead only if the reviewer blocked the slice: the blocking items, and who fixes each.

## Record
Filled in by the lead as each step finishes, and committed each time, not at the end.
- **Started from commit:** 7787030
- **Before the test-writer started (lead, 2026-12-19):** the suite on main gave `174 passed`; `gh auth status` showed jamminalley (matches the business stamp).
- **Tests commit:** 28e804e. The test-writer wrote 17 tests in the new file and changed the one job-list test in test_workflow_gate.py (name and expected set only); `git status` showed only those two files. Run by the lead (whole suite): `11 failed, 180 passed`.
  - The 11 failures: the `classify` job still exists (2 tests, one in each file); `workflow_dispatch` still has inputs; `render`'s `if` still reads `inputs.mode`; `contents` is still `write`; the file text still holds `classify`, `ANTHROPIC_API_KEY`, `recheck_unsure`, `inputs.` and `secrets.` (5 tests); a step still commits and pushes.
  - 7 new tests pass already (unchanged behaviour, point 8): a hand-run is possible; the push and schedule triggers; the push half of `render`'s `if`; `render` names `workflow_dispatch`; no job sets its own permissions; step05d_classify.py exists.
  - No test for point 10 or the diff part of point 7 (reviewer), or point 9 (lead check).
- **Code commit:** f5eadcb. The builder changed only .github/workflows/site.yml: the `classify` job and its comment deleted; `workflow_dispatch:` now a bare key with no inputs; `render`'s `if` ends `|| github.event_name == 'workflow_dispatch'`; `contents: read      # check out the code`; the header comment's classify lines deleted and the hand-run line reworded. `git diff 28e804e -- pipeline/tests` is empty. Run by the lead (whole suite): `191 passed in 1.04s`; `git status` afterwards showed no file changed by the run.
- **Reviewer verdict:** PASS, first round, nothing blocking and no other findings. All 10 judging points met; its own run gave `191 passed`. It confirmed no remaining `needs:` points at the deleted job, and that the tests read the real workflow file and were not changed since the tests commit.
- **Checked by the lead, not the reviewer:**
  - After the code, the suite passed and `git status` showed no tracked file changed by the run.
  - **The hand-run on GitHub from the slice branch (2026-12-19).** Before: the live site said "captions checked 14 Dec 2026", the newest Pages deployment was 8540661849 (commit 1d5e239, 14 December), and the `github-pages` environment allowed deployments from `main` only. The lead pushed the slice branch and ran the workflow on it by hand with no inputs: run 50455410257.
    - Job `render`: success with `contents: read`. Checkout, install, "Run the tests" (`191 passed in 0.69s` on GitHub's machine), "Render the committed list" and the Pages upload all succeeded. The three push-only steps were skipped, as they should be for a hand-run.
    - There was no `classify` job in the run. `stale-check` was skipped (not a scheduled run).
    - Job `deploy`: refused. GitHub's message: `Branch "slice/2-01-remove-classify-mode" is not allowed to deploy to github-pages due to environment protection rules.` So nothing was published.
    - Job `notify-failure`: opened issue #89 "Weekly rebuild FAILED (2026-12-19)", as expected.
    - After: the live site still said "captions checked 14 Dec 2026". GitHub's deployment list gained one record for the refused attempt (8682893535, state `failure`); the last successful one is still 8540661849.
    - Clean-up: #89 closed with a comment saying it was this check.
  - Proven later the same day: hand-run 50459516930 on `main` published successfully with the edited workflow (see the runlog, "hand-run publish").
  - Not proven by this check itself: a hand-run on `main` that goes all the way to publishing. `deploy` and its permissions were not changed by this slice. The first real proof is the Monday 21 December rebuild.
- **Issues opened:** #90 (chore, later: pipeline/README.md's "Scheduled rebuilds" section is out of date), found by the lead, not the reviewer. #89 was opened by the workflow during the lead's check and closed as part of it. #77 closed by this slice.
- **Still to do (needs Jim's OK, asked in DECISIONS-FOR-JIM.md):** delete the `ANTHROPIC_API_KEY` secret stored on GitHub. After the merge, `gh workflow view site.yml` is to be checked once main is pushed (see the runlog).
- **Merged as:** 69ed9d2 on 2026-12-19. The suite was run once more before and after the merge: `191 passed`. The slice branch was deleted here and on GitHub.
