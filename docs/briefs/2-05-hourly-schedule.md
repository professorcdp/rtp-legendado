# Brief 2-05: the Mac tries every hour until this week's rebuild is in

**Stage:** 2, a sturdier Monday run (issue #75)
**Status:** merged
**Branch:** slice/2-05-hourly-schedule

## Goal
The rebuild job on Jim's Mac is started every hour instead of only on Mondays at 09:00. An hourly start that finds this week's rebuild already in logs one "not due" line and stops at once, without using the network, keeping the Mac awake or taking the lock. A run that failed or was cut off is therefore tried again within the hour.

## Facts

### What SPEC.md says (Stage 2, quoted)
> - Hourly retry until this week's rebuild is in, with a lock file so two runs never overlap, and a stale lock never blocks (#75).

> **Exit, shown to be true:** [...]
> 4. Checked by the lead with Jim: the updated job is loaded on the Mac, an hourly tick logs "not due", and the next real Monday run publishes.

Rules for every stage (SPEC.md): "Helpers never touch the real Monday job on Jim's Mac, the Keychain, or GitHub settings. Those steps are done by the lead or by Jim." Tests never contact the network. The whole suite is one command, run in `pipeline/`: `.venv/bin/python -m pytest` (355 tests pass before this slice).

### How it works today
- `pipeline/tools/com.professorcdp.rtp-legendado.weekly.plist` is the schedule file for launchd (the Mac's built-in scheduler). A copy of it is installed by hand at `~/Library/LaunchAgents/`. Its `StartCalendarInterval` is one dict, `{Weekday: 1, Hour: 9, Minute: 0}` (Mondays 09:00), and `RunAtLoad` is true (it also runs at login). Its `ProgramArguments` copy `weekly_local.sh` from the job's own copy of the repository to `$TMPDIR` and run it with `--if-due`.
- `pipeline/tools/weekly_local.sh` is the rebuild script. In order, it: (a) takes a private copy of `weekly_gate.py` into the variable `GATE`; (b) takes the lock (`"$BASE_PYTHON" "$GATE" lock --dir "$LOCK" --pid $$`); (c) starts `caffeinate` to keep the Mac awake; (d) waits up to an hour for the network (`wait_net 3600`), and shows a "RTP list rebuild failed, see log" notification if it never comes; (e) checks `gh` is logged in; (f) `git fetch` and `git reset --hard origin/main` in its own copy of the repository (`$CLONE`); (g) only then, with `--if-due`, asks the gate whether a rebuild is due:
  ```bash
  last=$(git log -1 --format=%s --grep='^Weekly rebuild of the list (' origin/main | sed -E 's/.*\(([0-9-]+)\).*/\1/')
  due_line=$("$BASE_PYTHON" "$GATE" due --last "$last")
  ```
  `due` exits 0 when a rebuild is due and 4 when it is not, and prints a line such as `not due: last rebuild 2026-12-28, last Monday 2026-12-28`.
- So today every start, even one with nothing to do, keeps the Mac awake, uses the network and, with no network, waits an hour and shows a failure notification. Once a week that is fine. Every hour it is not: a Mac with no network would show a failure notification every hour although the week's rebuild is in.
- The "Weekly rebuild of the list (date)" commits are made only by this script, in `$CLONE`, and after its push `$CLONE`'s `origin/main` holds them. So `$CLONE` can answer "is this week's rebuild in?" without the network.
- Existing tests check this script by reading its text and with `bash -n`; they never run it (see the last section of `pipeline/tests/test_weekly_gate.py`). Running it would touch `~/Library`, the network and GitHub.

### What to build

**1. The schedule file** (`pipeline/tools/com.professorcdp.rtp-legendado.weekly.plist`).
- `StartCalendarInterval` becomes a single dict with only `Minute` = 0: every hour, on the hour. That includes Mondays at 09:00. No `Weekday`, no `Hour`.
- Do not use `StartInterval`: launchd runs a missed calendar time once when the Mac wakes, but skips missed `StartInterval` ticks.
- `Label`, `ProgramArguments` (still ending in `--if-due`), `RunAtLoad` (true), `StandardOutPath` and `StandardErrorPath` do not change.
- The comment at the top is updated: hourly, why (a failed or interrupted run is retried within the hour, #75), and that a start with nothing to do logs one "not due" line.

**2. An early, quiet "not due" answer in `weekly_local.sh`.**
- Placed after the block that copies the gate (so `$GATE` exists) and before the lock block.
- Only when the first argument is `--if-due` and `$CLONE/.git` exists.
- It reads the last rebuild date from what `$CLONE` already holds, with no fetch: the same `git log ... origin/main | sed ...` line as today, run as `git -C "$CLONE" log ...` with errors silenced, then asks `"$BASE_PYTHON" "$GATE" due --last "<that date>"`.
- If the gate exits 4 (not due): log the gate's line with `say`, remove the gate copy (`rm -f "$GATE"`), and `exit 0`. Nothing else happens: no lock, no `caffeinate`, no network, no notification, and no "=== weekly rebuild starting" line.
- Any other answer (due, or an error): carry on exactly as today. The existing check after the fetch (step 3 in the script) stays, because the fetch may show the rebuild is in after all.
- The script's header comment is updated to say launchd now starts it every hour and to describe the early answer.

**3. `README.md` (the one in the project's top folder).** The paragraph beginning "The list rebuilds itself every Monday at 09:00" and the "On the Mac:" paragraph are updated: the Mac's job starts every hour and does nothing unless this week's rebuild (due from Monday 09:00) is missing, so a failed or interrupted run is tried again within the hour; an hourly start with nothing to do writes one "not due" line to the log.

## Files it may touch
### Tests (test-writer)
- `pipeline/tests/test_weekly_schedule.py` (new)

### Code (builder)
- `pipeline/tools/com.professorcdp.rtp-legendado.weekly.plist`
- `pipeline/tools/weekly_local.sh`
- `README.md`

### Read only (for reference)
- `SPEC.md`, `docs/decisions/0011-weekly-rebuild-on-jims-mac.md`, `docs/decisions/0014-one-failure-report-a-week.md`
- `pipeline/tools/weekly_gate.py`, `pipeline/tests/test_weekly_gate.py`, `pipeline/tests/test_weekly_failure.py`

## Out of scope
- Any change to `weekly_gate.py`, the pipeline steps or `.github/workflows/`.
- Running `weekly_local.sh`, `launchctl` or `osascript`, or reading or writing anything under `~/Library`: the lead's steps. **No helper and no test may execute `weekly_local.sh`** (only `bash -n`, which checks syntax without running it).
- Limiting how many times a failing rebuild is retried (decision 0014 chose not to).
- `pipeline/README.md` (its out-of-date "Scheduled rebuilds" section is issue #90).
- Issues #91 and #92.

## How it will be judged
1. A test parses the schedule file with Python's `plistlib` and shows: `StartCalendarInterval` is a dict equal to `{"Minute": 0}`; there is no `StartInterval` key; `RunAtLoad` is true; `Label` is `com.professorcdp.rtp-legendado.weekly`; the last program argument copies `weekly_local.sh` and ends with `--if-due`; both log paths end in `Library/Logs/rtp-legendado.log`.
2. A test, reading the script's text with comment lines removed, shows a gate `due --last` call appears before the gate `lock --dir` call, and that it is reached through `git -C "$CLONE" log` on `origin/main`.
3. A test shows that, in the script's text with comment lines removed, nothing between the start of the file and that first `due --last` call starts `caffeinate`, calls `wait_net` or `net_ok`, runs `git fetch`, `git reset`, `git clone`, `gh ` or `notify ` (the `notify()` function's own definition line, which is above, does not count).
4. A test shows the script still has a second `due --last` call after its `git fetch` line.
5. A test shows the early answer is conditional on `--if-due`, and by reading: it also requires `$CLONE/.git`, exits 0 only when the gate exits 4, logs the gate's line, and removes the gate copy before exiting.
6. A test shows the script has no shell syntax error (`bash -n`).
7. By reading: the plist's comment and the script's header describe the hourly start; `README.md` describes it as built.
8. No test executes `weekly_local.sh`, contacts the network or touches `~/Library`; the whole suite passes with `.venv/bin/python -m pytest`, and the 355 earlier tests are unchanged and still pass.

## Done or checked by the lead
- **The early answer on the Mac.** Run the new `weekly_local.sh --if-due` by hand while this week's rebuild is in. Evidence: exit code 0, exactly one new log line, starting `not due:`, and no lock folder left behind.
- **The job's own copy of the repository gets the new script.** launchd runs the script from that copy, which is only updated by a run that gets past the "not due" answer. The lead updates it (a fetch and reset of that copy, which holds no work of its own). Evidence: the copy's `weekly_local.sh` matches main's.
- **Load the new schedule, with Jim's OK.** Copy the schedule file to `~/Library/LaunchAgents/` and reload the job with `launchctl`. Evidence: the installed file matches the repository's; `launchctl print` shows the job with the hourly calendar interval; the load-time start logs `not due`.
- **An hourly tick logs "not due".** Evidence: a log line stamped on the hour, starting `not due:`, written without anyone starting the job.
- **Not possible before merging:** the next real Monday run (4 January 2027) publishes, started by the new schedule. Recorded as "not yet proven" until then. The failure path (VPN notification, one report a week) has still never fired in a real run; nothing here forces a failure to try it.

**Blocks this slice:** any point above not met; a failing, fake or weakened test; a file changed outside the lists above; a security, privacy or data-loss risk; a secret in the code.

## Rework
Filled in by the lead only if the reviewer blocked the slice: the blocking items, and who fixes each.

## Record
Filled in by the lead as each step finishes, and committed each time, not at the end.
- **Started from commit:** 4b7bb50
- **Tests commit:** 1185153. 15 new tests in test_weekly_schedule.py. Run by the lead: `8 failed, 362 passed`.
  - 8 fail because the behaviour does not exist yet: the schedule is still Mondays 09:00, not `{Minute: 0}`; the only `due --last` call comes after the lock, after `caffeinate` and after the "weekly rebuild starting" line; nothing between the gate-copy block and the lock tests `--if-due`, `$CLONE/.git` or exit code 4.
  - 7 pass already, by design, as guards: no `StartInterval`, `RunAtLoad` true, the label, the program argument ending `--if-due`, the log paths, the second due check after the fetch, and `bash -n`.
  - For the builder: the tests take the early block to be the lines after the gate-copy `if ... fi` block and before the first `lock --dir` line; it must hold exactly one `exit 0` and no `exit 1` or `fail`. The gate-copy block's own `notify` (when the gate cannot be copied) is not counted against judging point 3; it stays as it is.
- **Code commit:** 8cf0ea4. The builder changed the schedule file, `weekly_local.sh` and the top-level `README.md`. Checked by the lead: no other file changed, the test file is untouched since the tests commit, and the whole suite gives `370 passed`. The builder did not run the script.
- **Reviewer verdict:** PASS, first round, no blocking items and no other findings. All 8 judging points met; the reviewer ran the suite itself (`370 passed`), confirmed the test file is identical to the tests commit, and noted the script has no `set -e`, so a "not due" answer or a git error in the early check cannot stop the script by accident.
- **Checked by the lead, not the reviewer:**
  - **The early answer on the Mac** (30 Dec 2026, 22:51, before merging). `bash pipeline/tools/weekly_local.sh --if-due` from the slice branch: exit code 0; exactly one new log line, `[2026-12-30 22:51:48] not due: last rebuild 2026-12-28, last Monday 2026-12-28`; no "weekly rebuild starting" line; no lock folder and no gate copy left behind.
  - **Order of the remaining steps.** The Mac job takes its script from GitHub's main, so its own copy can only get the new script after the merge and push. The step that could have needed a code change (the early answer) passed before merging; the steps below are the roll-out and follow the merge.
  - **The job's own copy of the repository has the new script** (30 Dec 2026, after the push). Fetched and reset to main (9d55ea6); its `weekly_local.sh` is identical to main's. Its working files were left in place.
  - **The new schedule is loaded, with Jim's OK** (30 Dec 2026, 23:04; Jim first asked why hourly, then said "ok, load the hourly schedule"). The schedule file was copied to `~/Library/LaunchAgents/` (identical to the repository's), then `launchctl bootout` and `launchctl bootstrap`, both exit 0. `launchctl print` shows the job with the calendar interval `"Minute" => 0`, `runs = 1`, `last exit code = 0`. The load-time start logged one line: `[2026-12-30 23:04:22] not due: last rebuild 2026-12-28, last Monday 2026-12-28`.
  - **Hourly ticks log "not due"** (read on 2 Jan 2027, 00:01). Since the load, the log gained 51 lines with nobody starting the job, every one a single `not due: last rebuild 2026-12-28, last Monday 2026-12-28` line, e.g. `[2026-12-31 04:00:59]`, `[2027-01-01 23:00:04]`, `[2027-01-02 00:00:04]`. `launchctl print` shows `runs = 52`, `last exit code = 0`. No "weekly rebuild starting" line, no failure and no other text in that stretch.
    - Some ticks are a few minutes past the hour (e.g. 03:09, 05:06): the Mac was asleep on the hour and ran the start when it next woke, as launchd does.
    - One line is stamped out of order: `[2026-12-30 22:01:15]` comes straight after the 23:04:22 load line. Not explained; the lines before and after it are in order. It does not affect the result.
  - **Not yet proven:** the Monday 4 January 2027 rebuild, the first started by the hourly schedule and the first with the auto-place step (slice 2-04). The failure path (VPN notification, one report a week) has still never fired in a real run.
- **Issues opened:** none. #75 closed by this slice.
- **Merged as:** 9d55ea6 (30 Dec 2026). Suite on main after the merge: `370 passed`.
