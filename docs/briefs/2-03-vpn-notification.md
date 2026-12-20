# Brief 2-03: the "turn off the VPN" notification, and one failure report a week

**Stage:** 2, a sturdier Monday run (SPEC.md)
**Status:** merged
**Branch:** slice/2-03-vpn-notification

## Goal
When RTP shows its bot check (which it does when Jim's VPN is on), the Monday rebuild on Jim's Mac fails like any other failure: the Mac shows only "RTP list rebuild failed, see log", or nothing. After this slice the rebuild script recognises that failure and shows a Mac notification telling Jim to turn off the VPN. And, because the Mac will soon retry every hour (slice 2-04), a failing rebuild reports itself on GitHub only once a week: later failed retries that week are written to the log only.

## Facts
From SPEC.md, Stage 2:
> - When RTP shows its bot check, the Mac shows a "turn off the VPN" notification and the run is retried at the next hour (#76).

> 2. A test shows a bot-check failure produces the VPN notification message.

From SPEC.md, "Rules for every stage":
> - **Tests never contact RTP or the translation service.** They run on saved sample data only (the September snapshot in `pipeline/snapshot/` and small made-up files).
> - **Tests never change the real data files** in `pipeline/data/` or the published page in `pipeline/site/`.
> - **Helpers never touch the real Monday job on Jim's Mac**, the Keychain, or GitHub settings. Those steps are done by the lead or by Jim.

From docs/decisions/0014-one-failure-report-a-week.md (Jim, 2026-12-20):
> The first failure of a week reports itself on GitHub as before. Later failed retries in the same week are written to the Mac's log only. A "week" starts on Monday at 09:00, the same rule that decides whether a rebuild is due. A failure counts as reported only once GitHub accepted the report, so a failure with no network is reported by a later retry.
>
> The "turn off the VPN" notification on the Mac (#76) is not limited: it shows on every run that RTP's bot check stops, because it is the prompt to act.

**Helpers never run `pipeline/tools/weekly_local.sh`.** It works on the real rebuild folder on Jim's Mac (`~/Library/Application Support/rtp-legendado`), contacts GitHub and can start a real rebuild. Tests never run it either; they may read its text. Tests use pytest's `tmp_path` for every file they write and never touch `~/Library`. **Helpers and tests never run `osascript`** and never show a real notification.

How tests are run: from inside `pipeline/`, `.venv/bin/python -m pytest`. The suite is 249 tests and passes at the starting commit. The suite also runs on GitHub on Linux with Python 3.12, so tests must not need macOS. `pipeline/tests/test_weekly_gate.py` (slice 2-02) shows how the gate is loaded by path with `importlib` and run as a subprocess; the new test file does the same in its own code and does not change that file.

### How the bot check shows up today
`pipeline/step01_catalogue.py` holds:
```
BLOCKED = "RTP returned an empty catalog or a bot-check page"
```
and stops in two ways, both starting with that text:
```
raise SystemExit(f"{BLOCKED} ({slug}, page {page}: 'Client Challenge')")
raise SystemExit(f"{BLOCKED}: 0 items in every category")
```
`pipeline/run_all.py` runs each step as a subprocess with the same output streams, and on a failed step stops with `step 'catalogue' failed with exit code 1`. So when RTP blocks the run, the output of `run_all.py` contains a line starting with the `BLOCKED` text (on the error stream), followed by the `step 'catalogue' failed` line.

### `pipeline/tools/weekly_local.sh` today (the parts this slice changes)
- `set -uo pipefail` is on. All output goes to the log: `exec >>"$LOG" 2>&1`.
- `HOME_DIR="$HOME/Library/Application Support/rtp-legendado"`. `BASE_PYTHON` may be `/usr/bin/python3`, which is **Python 3.9**.
- `say` writes a time-stamped line to the log. `notify() { osascript -e "display notification \"$1\" with title \"RTP Legendado\"" || true; }` shows a Mac notification; its text is placed inside double quotes in an AppleScript string, so the text must not contain a double quote or a backslash.
- `$GATE` is the script's private copy of `weekly_gate.py`, made before the lock is taken, and it is called as `"$BASE_PYTHON" "$GATE" <command> ...`. It exists for the whole run.
- The `fail` function, called as `fail "some text"` for every failure after the run has started:
```
fail() {
  say "FAILED: $*"
  local week_ago open body
  week_ago=$(date -u -v-7d +%Y-%m-%d)
  body="The weekly rebuild on Jim's Mac failed: $*
  ...(the last 25 log lines, and what to do)..."
  if ! wait_net 600; then
    say "no network: cannot reach GitHub to open the FAILED issue"
    notify "RTP list rebuild failed, see log"
    exit 1
  fi
  if [ "$(gh api user --jq .login 2>/dev/null)" != "$GH_ACCOUNT" ]; then
    say "gh is not logged in as $GH_ACCOUNT; cannot open the FAILED issue"
    notify "RTP list rebuild failed, see log"
    exit 1
  fi
  open=$(gh issue list ... the open "Weekly rebuild FAILED" issue made in the last 7 days, if any ...)
  if [ -n "$open" ]; then
    gh issue comment "$open" --repo "$GH_REPO" --body "$body" && say "commented on #$open"
  else
    gh issue create --repo "$GH_REPO" --title "Weekly rebuild FAILED ($(date -u +%Y-%m-%d))" \
      --label bug --label "priority: now" --assignee "$GH_ACCOUNT" --body "$body" && say "opened a FAILED issue"
  fi
  exit 1
}
```
- Step 7, where the pipeline runs (`TMP` is a fresh temporary folder made just above):
```
say "running the pipeline"
"$VENV/bin/python" run_all.py || fail "the pipeline stopped (see the log above)"
```

### What is added to `pipeline/tools/weekly_gate.py`
The file stays standard library only and must run on **Python 3.9**. Everything it has today (`last_monday`, `is_due`, `acquire_lock`, `release_lock`, the `lock`, `due` and `release` commands and their exit codes 0, 3 and 4) stays exactly as it is.

**Recognising the bot check.**
- `BOT_CHECK_MARKER`: a constant equal to `"RTP returned an empty catalog or a bot-check page"`, the same text as `BLOCKED` in `step01_catalogue.py`. (It is a copy, because the gate runs alone from a temporary file and cannot import the pipeline. A test keeps the two the same.)
- `VPN_MESSAGE`: a constant, the notification text: `"RTP showed its bot check. Turn off the VPN; the rebuild will try again."` It contains no double quote and no backslash.
- `failure_kind(text)`: returns `"bot-check"` when `text` contains `BOT_CHECK_MARKER`, otherwise `"other"`. Empty text or `None` is `"other"`.
- `notification_for(kind)`: returns `VPN_MESSAGE` for `"bot-check"`, and `"RTP list rebuild failed, see log"` for anything else.

**One report a week.** The state is one small file holding the date (as `YYYY-MM-DD`) of the Monday that starts the week in which a failure was last reported.
- `should_report(state_text, now)`: `state_text` is the file's content, or `None`/empty when there is no file. Returns `False` only when `state_text`, with surrounding white space removed, is a valid `YYYY-MM-DD` date on or after `last_monday(now)`. Returns `True` for `None`, empty text, text that is not a date, and an earlier date. `now` is a `datetime` in local time, as for `is_due`.
- `mark_reported(state_file, now)`: writes `last_monday(now)` as `YYYY-MM-DD` to `state_file`, replacing what it held. The folder it is in exists.

**The command line** gains three commands:
- `weekly_gate.py failure --output FILE`: reads `FILE` (the pipeline's saved output; decode it leniently, so an odd byte never stops it). Bot check: prints `VPN_MESSAGE` and exits **5**. Anything else: prints `other` and exits **0**. A file that is missing or cannot be read: exit 1 or 2, never 0 or 5.
- `weekly_gate.py report-check --state FILE`: exits **0** after printing `report` when a failure should be reported (including when `FILE` does not exist); exits **6** after printing `log-only` when one was already reported this week.
- `weekly_gate.py report-done --state FILE`: marks this week as reported (as `mark_reported` with the current local time) and exits 0.
- As today, a wrong or missing argument or any unexpected error exits 1 or 2, never one of the answer codes 0, 3, 4, 5, 6.

### What changes in `weekly_local.sh`
1. **Step 7 saves the pipeline's output and asks the gate what went wrong.** The pipeline's output still goes to the log as it is produced, and a copy is kept in `"$TMP/pipeline.out"` (for example `"$VENV/bin/python" run_all.py 2>&1 | tee "$TMP/pipeline.out"`; with `pipefail` on, the pipeline's own exit code still decides success or failure). When the pipeline failed, the script calls `"$BASE_PYTHON" "$GATE" failure --output "$TMP/pipeline.out"`:
   - Exit 5: `notify` with the text the gate printed, then `fail "RTP showed its bot check; is the VPN on? (see the log above)"`.
   - Any other exit code, including an error from the gate: `fail "the pipeline stopped (see the log above)"`, as today. A gate problem must never hide the failure.
2. **`fail` reports once a week.** The state file is `"$HOME_DIR/failure-reported"`. Straight after `say "FAILED: $*"`, `fail` calls `"$BASE_PYTHON" "$GATE" report-check --state <state file>`:
   - Exit 6: `say` one line (for example `say "already reported this week; not reporting again"`) and `exit 1`, without waiting for the network and without contacting GitHub.
   - Any other exit code (0, or an error from the gate): carry on and report exactly as today. If in doubt, report.
   After `gh issue comment` or `gh issue create` succeeds, and only then, `fail` calls `"$BASE_PYTHON" "$GATE" report-done --state <state file>`. The two existing `say` lines ("commented on #..." and "opened a FAILED issue") stay. When the report could not be made (no network, `gh` not logged in, or the `gh` command failed) the week is not marked, so the next retry tries again.
3. The comment block at the top of the script gains two or three lines: a bot-check failure shows a "turn off the VPN" notification, and only the first failure of a week is reported on GitHub.

Everything else in the script stays exactly as it is: the lock, the due check, steps 1 to 6, 8 and 9, the text of the issue body, the failure paths that come before `fail` is used, and the fact that `fail` always ends with `exit 1`.

## Files it may touch
### Tests (test-writer)
- pipeline/tests/test_weekly_failure.py (new)
### Code (builder)
- pipeline/tools/weekly_gate.py
- pipeline/tools/weekly_local.sh
### Read only (for reference)
- SPEC.md
- docs/decisions/0014-one-failure-report-a-week.md
- pipeline/tests/test_weekly_gate.py (for style; not changed)
- pipeline/step01_catalogue.py
- pipeline/run_all.py
- pipeline/pytest.ini

## Out of scope
- The launchd schedule file (`com.professorcdp.rtp-legendado.weekly.plist`) and the hourly tick: slice 2-04.
- Detecting a bot check anywhere other than step 1 (`step01_catalogue.py` is not changed, nor is `run_all.py`).
- Stopping retries after a number of failures (decision 0014 rejected it).
- The failures that happen before `fail` is used (no network at the start, `gh` on the wrong account, a missing gate): they still show "RTP list rebuild failed, see log" each time.
- #91 (two runs taking over one stale lock in the same instant).
- README.md and pipeline/README.md.
- Running `weekly_local.sh` or `osascript`, loading or unloading the launchd job, or touching `~/Library`: the lead's steps.

## How it will be judged
1. **A bot-check failure produces the VPN notification message.** `failure_kind` is `"bot-check"` for output that contains each of step 1's two stopping messages (built from the real `BLOCKED` text, with ordinary pipeline lines before and the `step 'catalogue' failed with exit code 1` line after), and `notification_for("bot-check")` is `VPN_MESSAGE`. `VPN_MESSAGE` mentions the VPN, and contains no double quote and no backslash.
2. **Other failures do not.** `failure_kind` is `"other"` for: output of a different failing step (for example a traceback and `step 'translate' failed with exit code 1`); empty text; `None`. `notification_for("other")` is `"RTP list rebuild failed, see log"`.
3. **The marker cannot drift.** A test shows `BOT_CHECK_MARKER` in the gate equals `BLOCKED` in `step01_catalogue.py` (by importing it or by reading the file's text).
4. **The first failure of a week is reported.** `should_report` is `True` for: `None`; empty text; text that is not a date; the Monday of the week before; and, on a Monday at 09:00:00, the previous Monday's date (a new week has started).
5. **Later failures that week are not.** `should_report` is `False` for this week's Monday date on a Tuesday, on the following Sunday, and on the next Monday at 08:59; and when the text has a trailing newline.
6. `mark_reported` writes the week's Monday; `should_report` on what it wrote, with the same `now`, is `False`; it replaces an older date already in the file.
7. A sequence end to end, with `tmp_path`: no state file, so report; mark reported; the next hour, log only; the following Monday at 09:00, report again.
8. The command line, run as a subprocess with the test's own Python: `failure` on a file holding a bot-check output exits 5 and prints `VPN_MESSAGE`; on a file holding another failure exits 0 and prints `other`; on a missing file exits with a code that is none of 0, 3, 4, 5, 6. `report-check` with no state file exits 0 and prints `report`; after `report-done` on the same file, `report-check` exits 6 and prints `log-only`, and the file holds a `YYYY-MM-DD` date that is a Monday. A missing argument exits with a code that is none of 0, 3, 4, 5, 6.
9. `weekly_gate.py` still imports nothing outside the standard library and still compiles under Python 3.9 syntax (the existing test in `test_weekly_gate.py` checks this and must still pass).
10. From the text of `weekly_local.sh` (tests may read the file; they never run it): it calls the gate with `failure`, `report-check` and `report-done`; it names `pipeline.out`; `bash -n` on the file reports no syntax error (the existing test checks this and must still pass).
11. Tests use `tmp_path` only, never `~/Library`, never the network, never `osascript`, and never run `weekly_local.sh`. The whole suite passes with `.venv/bin/python -m pytest`.
12. In the code (reviewer, from the diff against the starting commit): in `weekly_local.sh` only the three listed changes were made, and each exit-code case under "What changes" is handled as written. In particular: the pipeline's output still reaches the log, and a failed pipeline is still treated as failed (the saved copy must not hide its exit code); a gate error never stops a failure from being reported; the week is marked as reported only after `gh` accepted the comment or the new issue; and `fail` always ends with `exit 1`. In `weekly_gate.py` nothing that existed before was changed in behaviour. No file outside "Files it may touch" changed.

## Done or checked by the lead
- **After the code:** run the suite, then `git status`. Evidence: the suite passes and no tracked file was changed by the run.
- **Python 3.9:** `/usr/bin/python3` (3.9 on Jim's Mac) runs the three new gate commands on files in a scratch folder. Evidence: `failure` on a made-up bot-check output prints the VPN message with exit code 5; `report-check`, `report-done`, `report-check` give exit codes 0, 0, 6.
- **The notification shows on the Mac.** The lead shows the VPN message once with the same `osascript` line the script uses. Evidence: `osascript` exits 0 (and Jim may see the banner).
- **Not done before the merge, on purpose:** the lead does not run `weekly_local.sh` by hand. A run by hand updates the script's own copy of the repository on the Mac, and the Monday 21 December rebuild must use the script it has always used. The new failure path is first exercised for real after that run; checking it goes in the brief for slice 2-04.

**Blocks this slice:** any point above not met; a failing, fake or weakened test; a file changed outside the lists above; a security, privacy or data-loss risk; a secret in the code.

## Rework
Filled in by the lead only if the reviewer blocked the slice: the blocking items, and who fixes each.

## Record
Filled in by the lead as each step finishes, and committed each time, not at the end.
- **Started from commit:** 2c73cce (the suite on main gave `249 passed`)
- **Tests commit:** c4aa022. The test-writer wrote 33 tests in the one new file; `git status` showed only that file. Run by the lead (whole suite): `33 failed, 249 passed`.
  - Most fail with `AttributeError`: the gate has no `BOT_CHECK_MARKER`, `VPN_MESSAGE`, `failure_kind`, `notification_for`, `should_report` or `mark_reported` yet.
  - 7 command-line tests fail because the gate only knows `lock`, `due` and `release` (it prints its usage and exits 2). The missing-file and missing-argument tests make a valid call first, so today's exit 2 cannot pass them by accident.
  - 1 standard-library test fails because it first requires `failure_kind` to exist.
  - 2 script-text tests fail: the script has no `"$GATE" failure`, `report-check` or `report-done` call, and no `pipeline.out` or `failure-reported`.
  - No new test passes already. No test for point 11's "whole suite passes" (lead check) or point 12 (reviewer).
  - The test-writer's note: its standard-library check needs Python 3.10 or newer to do the full check (the project's environment and GitHub both are).
- **Code commit:** 048e14a. The builder added to pipeline/tools/weekly_gate.py (the two constants, `failure_kind`, `notification_for`, `should_report`, `mark_reported`, and the `failure`, `report-check` and `report-done` commands) and changed pipeline/tools/weekly_local.sh (step 7 keeps a copy of the pipeline's output with `tee` and reads the pipeline's own exit code from `PIPESTATUS`; a bot check shows the VPN notification before `fail`; `fail` asks `report-check` first and stops at exit 6; `report-done` runs only after `gh` succeeded; three comment lines; one new variable, `REPORT_STATE`). `git diff c4aa022 -- pipeline/tests` is empty. Run by the lead (whole suite): `282 passed in 1.50s`; `git status` afterwards showed no file changed by the run.
  - The builder reported it never ran weekly_local.sh or `osascript` and never touched `~/Library`. The Mac's rebuild folder still holds only `repo` and `venv`.
  - The builder's notes: `mark_reported` writes the date with a trailing newline; a missing output file exits 1; a state file that cannot be read exits 1, which the script treats as "report".
- **Reviewer verdict:** PASS, first round, nothing blocking. All 12 judging points met; its own run gave `282 passed`; `git status` was clean after the review. It read the script's diff and confirmed: the pipeline's output still reaches the log and its own exit code (`PIPESTATUS[0]`) decides failure; a gate error never stops a failure from being reported; the week is marked only after `gh` succeeded; `fail` still ends with `exit 1`. One other finding:
  1. A date in the state file that is ahead of today (the Mac's clock was wrong when it was written, or the file was edited by hand) would send every failure to the log only until that date. Only `mark_reported` writes the file, so it is unlikely. Suggested: chore, later.
- **Checked by the lead, not the reviewer (2026-12-20):**
  - After the code, the suite passed (`282 passed`) and `git status` showed no tracked file changed by the run.
  - **Python 3.9:** `/usr/bin/python3` (3.9.6) ran the new gate commands on files in a scratch folder. `failure` on a made-up bot-check output printed `RTP showed its bot check. Turn off the VPN; the rebuild will try again.` with exit code 5. `report-check`, `report-done`, `report-check` printed `report`, nothing, `log-only` with exit codes 0, 0, 6; the state file held `2026-12-14` (this week's Monday).
  - **The notification:** the VPN message shown once with the script's own `osascript` line; `osascript` exited 0. Not confirmed: that Jim saw the banner.
  - `bash -n` on the script: no error. The Mac's rebuild folder still holds only `repo` and `venv` (no lock, no state file).
  - **Not done, on purpose:** `weekly_local.sh` was not run by hand, so the Monday 21 December rebuild uses the script it has always used. **Still to check, in slice 2-04:** the new failure path in a real run (a bot check showing the VPN notification from the script, one GitHub report and then `already reported this week`).
- **Issues opened:** #92 (chore, later: a future date in the state file would silence GitHub failure reports), from the reviewer's finding. #76 closed.
- **Merged as:** 2edd1ed on 2026-12-20. The suite was run once more before and after the merge: `282 passed`.
