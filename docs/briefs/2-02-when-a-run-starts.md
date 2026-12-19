# Brief 2-02: the rules for when a rebuild run starts

**Stage:** 2, a sturdier Monday run (SPEC.md)
**Status:** merged
**Branch:** slice/2-02-when-a-run-starts

## Goal
The Monday rebuild script on Jim's Mac (`pipeline/tools/weekly_local.sh`) decides in plain shell whether to start: it stops if a lock folder exists, and it stops if this week's rebuild is already in. A lock left behind by a run that was killed blocks every later run for ever. After this slice the two decisions live in a small Python file that can be tested, the lock records which process holds it, and a lock whose process is gone is treated as stale and taken over. So a run does nothing when this week's rebuild is in, does nothing when another run is going, starts when a lock is stale, and starts again after a failed run.

## Facts
From SPEC.md, Stage 2:
> - Hourly retry until this week's rebuild is in, with a lock file so two runs never overlap, and a stale lock never blocks (#75).

> 1. Tests show: a run does nothing when this week's rebuild is in; does nothing when another run is going; starts when a lock is stale; and starts again after a failed run.

From SPEC.md, "Rules for every stage":
> - **Tests never contact RTP or the translation service.** They run on saved sample data only (the September snapshot in `pipeline/snapshot/` and small made-up files).
> - **Tests never change the real data files** in `pipeline/data/` or the published page in `pipeline/site/`.
> - **Helpers never touch the real Monday job on Jim's Mac**, the Keychain, or GitHub settings. Those steps are done by the lead or by Jim.

**Helpers never run `pipeline/tools/weekly_local.sh`.** It works on the real rebuild folder on Jim's Mac (`~/Library/Application Support/rtp-legendado`), contacts GitHub and can start a real rebuild. Tests never run it either; they may read its text. Tests use pytest's `tmp_path` for every lock folder and never touch `~/Library`.

How tests are run: from inside `pipeline/`, `.venv/bin/python -m pytest`. The suite is 191 tests and passes at the starting commit. `pipeline/pytest.ini` sets `pythonpath = .` (the `pipeline/` folder), so a test reaches the new file by adding `pipeline/tools` to `sys.path` itself, or by loading it by path with `importlib`. The suite also runs on GitHub on Linux with Python 3.12, so tests must not need macOS.

### `pipeline/tools/weekly_local.sh` today (the two parts this slice replaces)
The lock, near the top, before anything else is done:
```
# Only one run at a time
LOCK="$HOME_DIR/lock"
if ! mkdir "$LOCK" 2>/dev/null; then
  say "another rebuild is running (or a stale $LOCK); stopping"
  exit 0
fi
trap 'rmdir "$LOCK" 2>/dev/null' EXIT
```
The "is a rebuild due?" check, step 3, after the script's own copy of the repository has been updated from GitHub:
```
if [ "${1:-}" = "--if-due" ]; then
  dow=$(date +%u); hour=$(date +%H)
  back=$((dow - 1)); [ "$dow" = 1 ] && [ "$hour" -lt 9 ] && back=7
  last_monday=$(date -v-"${back}"d +%Y-%m-%d)
  last=$(git log -1 --format=%s --grep='^Weekly rebuild of the list (' origin/main | sed -E 's/.*\(([0-9-]+)\).*/\1/')
  if [[ -n "$last" && ! "$last" < "$last_monday" ]]; then
    say "not due: last rebuild $last, last Monday $last_monday"
    exit 0
  fi
  say "due: last rebuild ${last:-never}, last Monday $last_monday"
fi
```
Other facts about the script:
- `HOME_DIR="$HOME/Library/Application Support/rtp-legendado"`, `CLONE="$HOME_DIR/repo"` (the script's own copy of the repository).
- `BASE_PYTHON` is `/Library/Frameworks/Python.framework/Versions/3.13/bin/python3` if it exists, otherwise `/usr/bin/python3`, which is **Python 3.9**. The Python environment with the project's packages is only created later in the script (step 5).
- `say` writes a time-stamped line to the log; `notify "text"` shows a Mac notification; `fail "text"` logs, opens a "Weekly rebuild FAILED" issue and exits 1.
- launchd does not run the script from the repository. It runs `cp "<CLONE>/pipeline/tools/weekly_local.sh" "$TMPDIR/rtp-legendado-weekly.sh" && exec /bin/bash "$TMPDIR/rtp-legendado-weekly.sh" --if-due`. So when launchd runs it, the script's own folder is `$TMPDIR` and holds nothing else; its process command line contains `rtp-legendado-weekly.sh`. Run by hand from a checkout, its command line contains `weekly_local.sh`.
- Step 2 of the script runs `git reset --hard origin/main` in `CLONE`, which can replace any file under `CLONE` in the middle of the run.

### The new file: `pipeline/tools/weekly_gate.py`
Standard library only, and it must run on **Python 3.9** (no `match`, no `X | None` annotations evaluated at run time). It never contacts the network and never reads the clock or the process table except through the two places named below, so tests can supply both.

**The due rule** (the same rule the shell uses today):
- `last_monday(now)`: `now` is a `datetime` in local time. Returns the `date` of the most recent Monday whose 09:00 has been reached: on a Monday before 09:00 it is the Monday a week earlier; on a Monday at 09:00:00 or later it is that day; on any other day it is that week's Monday.
- `is_due(last_rebuild, now)`: `last_rebuild` is the date text from the newest "Weekly rebuild of the list (YYYY-MM-DD)" commit, or empty/`None` when there is none. Returns `False` (not due) only when `last_rebuild` is a valid `YYYY-MM-DD` date on or after `last_monday(now)`. Returns `True` when it is empty, `None`, not a valid date, or earlier than `last_monday(now)`.

**The lock.** The lock is a folder (as today) that holds one file, `pid`, containing the process id of the run that holds it, as decimal text.
- `acquire_lock(lock_dir, pid, is_running=..., now=...)` returns a text result: `"acquired"`, `"took-over-stale"` (a stale lock was found, removed and taken) or `"held"` (another run is going; nothing was changed).
  - No lock folder: create it (the parent folder exists), write `pid`, return `"acquired"`. Creating the folder is the atomic step: if two runs race, the one whose `mkdir` fails must not take the lock unless the lock it then finds is stale.
  - Lock folder with a readable `pid` file: if `is_running(that pid)` is true, return `"held"`. If false, the lock is stale: take it over.
  - Lock folder with no `pid` file, or a `pid` file that is not a number (the old script made an empty folder): it is `"held"` while the folder is less than 6 hours old (by its modification time, compared with `now`), and stale once it is 6 hours old or older.
  - Taking over a stale lock leaves a lock folder whose `pid` file holds the new `pid`.
- `release_lock(lock_dir, pid)`: removes the lock folder only if its `pid` file holds `pid`. A lock held by a different pid, or no lock at all, is left alone without an error.
- `is_running` is a function `pid -> bool`. The default one, used by the command line, says a pid is running only when a process with that id exists **and** its command line contains `rtp-legendado-weekly` or `weekly_local`. (It reads the command line with `ps -p <pid> -o command=`.) The command-line check is what stops a recycled process id, now belonging to some unrelated program, from keeping a stale lock alive. Tests pass their own `is_running`; at most one or two tests use the default, with a pid that cannot exist and with the test's own process (which is pytest, not a rebuild, so it counts as not running).
- `now` defaults to the current local time.

**The command line** (how the shell script uses it), with these exit codes:
- `weekly_gate.py lock --dir DIR --pid PID`: exit 0 after printing `acquired` or `took-over-stale`; exit 3 after printing `held`.
- `weekly_gate.py due --last TEXT` (`TEXT` may be empty): prints one line and exits 0 when due, 4 when not due. The line is `due: last rebuild <TEXT or "never">, last Monday <date>` or `not due: last rebuild <TEXT>, last Monday <date>`.
- `weekly_gate.py release --dir DIR --pid PID`: exit 0.
- A wrong or missing argument, or any unexpected error: exit 2 (argparse's own code for bad arguments) or 1, never 0, 3 or 4. So the shell can tell "the gate could not decide" from a real answer.

### What changes in `weekly_local.sh`
1. Near the top, before the lock, the script finds the gate file and takes a private copy, so the later `git reset --hard` cannot change it mid-run: look for `weekly_gate.py` next to the script itself first (a run by hand from a checkout), otherwise at `$CLONE/pipeline/tools/weekly_gate.py` (a run by launchd from `$TMPDIR`); copy it to a temporary file; use only the copy from then on. If neither exists or the copy fails: log it, `notify "RTP list rebuild failed, see log"`, exit 1, without touching the lock.
2. The lock: `"$BASE_PYTHON" <gate copy> lock --dir "$LOCK" --pid $$`.
   - Exit 0: carry on; log one line when the answer was `took-over-stale` (for example `say "removed a stale lock left by an earlier run"`). Set the `EXIT` trap to release the lock through the gate (`release --dir "$LOCK" --pid $$`) and remove the temporary gate copy.
   - Exit 3: `say "another rebuild is running; stopping"` and `exit 0`, as today. The trap must not be set in this case: a run that did not get the lock must never remove it.
   - Any other exit code: log it, `notify "RTP list rebuild failed, see log"`, `exit 1`. The run must not start.
3. Step 3 (`--if-due`): `last` is still worked out by the same `git log ... | sed` line. Then `"$BASE_PYTHON" <gate copy> due --last "$last"`; its printed line goes to the log through `say`.
   - Exit 4: `exit 0` (not due).
   - Exit 0: carry on (due).
   - Any other exit code: `fail "could not work out whether a rebuild is due"`.
   The `date -v` arithmetic and the `dow`, `hour`, `back`, `last_monday` shell variables are deleted.
4. The comment block at the top of the script gains two or three lines about the lock (it records the process id; a lock whose process is gone is taken over).

Change 1 calls `notify` before the place where `notify` is defined today (just above `fail`). So the one-line `notify` definition may move up to just before the gate block, with its body unchanged. (Added by the lead on 2026-12-19, after the code step, when the builder reported doing this. It follows from change 1.)

Everything else in the script stays exactly as it is, including the order: lock first, then the network wait, the `gh` check, updating `CLONE`, then the due check.

## Files it may touch
### Tests (test-writer)
- pipeline/tests/test_weekly_gate.py (new)
### Code (builder)
- pipeline/tools/weekly_gate.py (new)
- pipeline/tools/weekly_local.sh
### Read only (for reference)
- SPEC.md
- pipeline/tests/ (existing tests, for style)
- pipeline/pytest.ini
- pipeline/tools/com.professorcdp.rtp-legendado.weekly.plist

## Out of scope
- The launchd schedule file (`com.professorcdp.rtp-legendado.weekly.plist`): the hourly tick is slice 2-04.
- RTP's bot check and the "turn off the VPN" notification (slice 2-03).
- How often a failing run reports itself (the `fail` function): a later slice. `fail`, `notify`, `wait_net` and steps 1, 2 and 4 to 9 of the script are not changed.
- The rebuild commit carries a UTC date while "last Monday" is local. That is how it works today and it stays.
- README.md and pipeline/README.md.
- Running `weekly_local.sh`, loading or unloading the launchd job, or touching `~/Library`: the lead's steps.

## How it will be judged
1. **This week's rebuild is in: a run does nothing.** `is_due` is `False` for: a Tuesday with `last_rebuild` that week's Monday; a Sunday with `last_rebuild` the Monday six days before; a Monday at 08:59 with `last_rebuild` the Monday a week before; a `last_rebuild` later in the week than Monday (a late run).
2. **This week's rebuild is missing: a run is due.** `is_due` is `True` for: a Monday at 09:00:00 with `last_rebuild` the Monday a week before; a Wednesday with `last_rebuild` the previous week's Monday; `last_rebuild` empty; `None`; text that is not a date. `last_monday` is tested directly on a Monday before 09:00, a Monday at 09:00, and a midweek day, including a week that crosses a year end.
3. **Another run is going: a run does nothing.** With a lock whose pid `is_running` says is alive, `acquire_lock` returns `"held"`, and the lock folder and its `pid` file are unchanged.
4. **A stale lock never blocks.** With a lock whose pid `is_running` says is gone, `acquire_lock` returns `"took-over-stale"` and the `pid` file holds the new pid. A lock folder with no `pid` file (and one with a non-number in it) is `"held"` when less than 6 hours old and taken over when 6 hours old or older.
5. **A failed run does not block the next.** Two sequences are tested end to end: (a) run A acquires, releases (a run that failed cleanly), run B then gets `"acquired"`; (b) run A acquires and dies without releasing, run B then gets `"took-over-stale"`. In both, `is_due` with no new rebuild is still `True`.
6. `release_lock` removes the lock only for the pid that holds it; called with another pid, or with no lock present, it changes nothing and raises nothing.
7. The default `is_running` is `False` for a pid that does not exist and `False` for the test's own process id (a live process that is not a rebuild).
8. The command line, run as a subprocess with the test's own Python: `lock` exits 0 and prints `acquired` on a free folder, and exits 3 and prints `held` when the lock is held (use a fresh, pid-less lock folder, which is "held" for 6 hours, so no live rebuild process is needed); `lock` on a lock whose pid does not exist exits 0 and prints `took-over-stale`; `due --last ""` exits 0 and its line starts `due: last rebuild never`; `due` with today's date exits 4 and its line starts `not due:`; `release` exits 0; a missing argument exits with a code that is none of 0, 3, 4.
9. `weekly_gate.py` imports nothing outside the standard library and compiles under Python 3.9 syntax (a test may check this with `ast.parse(source, feature_version=(3, 9))` and by listing its imports).
10. From the text of `weekly_local.sh` (tests may read the file; they never run it): it calls the gate with `lock`, `due` and `release`; it no longer contains `mkdir "$LOCK"`, `rmdir "$LOCK"` or `date -v-"${back}"d`; `bash -n` on the file reports no syntax error (skip that one test if `bash` is not installed).
11. Tests use `tmp_path` only, never `~/Library`, never the network, and never run `weekly_local.sh`. The whole suite passes with `.venv/bin/python -m pytest`.
12. In the code (reviewer, from the diff against the starting commit): in `weekly_local.sh` only the four listed changes were made, and each of the exit-code cases under "What changes" is handled as written; in particular a run that was refused the lock never removes it, and a gate that cannot be found or gives an unexpected exit code never lets a rebuild start. No file outside "Files it may touch" changed.

## Done or checked by the lead
- **After the code:** run the suite, then `git status`. Evidence: the suite passes and no tracked file was changed by the run.
- **Python 3.9:** `/usr/bin/python3` (3.9 on Jim's Mac) runs `weekly_gate.py due --last 2026-12-14`. Evidence: it answers `not due` with exit code 4 (run before Monday 21 December 09:00).
- **The real script on Jim's Mac, by hand, after the reviewer passes and before the merge.** Safe only while this week's rebuild is in (the 14 December one, until Monday 21 December 09:00), so every run below must end at "not due" and never start a rebuild. The lead first confirms that with the gate's `due` command, checks no rebuild is going and no lock exists, then runs `pipeline/tools/weekly_local.sh --if-due` from the slice branch three times and reads `~/Library/Logs/rtp-legendado.log` after each:
  1. No lock. Evidence: the log says "not due: last rebuild 2026-12-14, last Monday 2026-12-14" and the lock folder is gone afterwards.
  2. A planted stale lock (a lock folder whose `pid` file holds a pid that does not exist). Evidence: the log says a stale lock was removed, then "not due"; the lock folder is gone afterwards.
  3. A planted held lock (a fresh lock folder with no `pid` file). Evidence: the log says "another rebuild is running; stopping", and the planted folder is still there, untouched. The lead then removes it.
- **Not done before the merge, on purpose:** the launchd path (the script copied to `$TMPDIR`, with the gate found in the script's own copy of the repository) cannot be checked until that copy holds the merged code, and the lead does not update it before the Monday 21 December rebuild, so that run uses the script it has always used. It is checked after that run, and recorded in the runlog and in the brief for slice 2-04.

**Blocks this slice:** any point above not met; a failing, fake or weakened test; a file changed outside the lists above; a security, privacy or data-loss risk; a secret in the code.

## Rework
Filled in by the lead only if the reviewer blocked the slice: the blocking items, and who fixes each.

## Record
Filled in by the lead as each step finishes, and committed each time, not at the end.
- **Started from commit:** 7753cdc
- **Before the test-writer started (lead, 2026-12-19):** the suite on main gave `191 passed`. With Jim's yes, the lead deleted the unused `ANTHROPIC_API_KEY` secret from GitHub (left over from slice 2-01); `gh secret list` is now empty. The Mac's rebuild folder holds no lock, and the log's last line is the 14 December push.
- **Tests commit:** d2c29be. The test-writer wrote 40 tests in the one new file; `git status` showed only that file. Run by the lead (whole suite): `10 failed, 192 passed, 29 errors` (the 192 are the 191 earlier tests plus 1 new).
  - 29 errors: every test of the gate's functions (points 1 to 7) stops at its fixture, because `pipeline/tools/weekly_gate.py` does not exist yet.
  - 10 failures: the 7 command-line tests (the gate file is missing; the missing-argument test asserts the file exists first, so a "no such file" exit code cannot pass by accident); the Python 3.9 and standard-library test (file missing); and the two script-text tests (the script does not call the gate yet and still has `mkdir "$LOCK"`).
  - 1 new test passes already: `bash -n` finds no syntax error in the script as it is. It guards against the builder breaking it.
  - No test for point 11 (lead check) or point 12 (reviewer).
  - The test-writer's notes: the pid-less lock tests set the folder's time with `os.utime` and pass `now` as a local time, so the gate must compare in local time; the default `is_running` tests call `ps` and work on macOS and Linux.
- **Code commit:** 7391be4. The builder wrote pipeline/tools/weekly_gate.py (standard library only: `last_monday`, `is_due`, `acquire_lock`, `release_lock`, a default `is_running` that asks `ps`, and the `lock`, `due`, `release` command line) and changed pipeline/tools/weekly_local.sh (a private copy of the gate is taken before the lock; the lock and the due check go through the gate with the exit codes handled as the brief says; the trap releases through the gate; the `date -v` arithmetic is gone; three comment lines added). `git diff d2c29be -- pipeline/tests` is empty. Run by the lead (whole suite): `231 passed in 1.02s`; `git status` afterwards showed no file changed by the run.
  - One thing beyond the four listed changes, reported by the builder: the one-line `notify` definition moved up above the gate block, body unchanged, because the gate-not-found path calls it before the lock. The lead added a sentence to "What changes" saying this is allowed.
  - The builder reported it never ran weekly_local.sh and never touched `~/Library`. The Mac's rebuild folder still holds only `repo` and `venv` (no lock), as before.
- **Reviewer verdict:** PASS, first round, nothing blocking. All 12 judging points met; its own run gave `231 passed`; `git status` was clean after the review. It read every exit-code case in the script and confirmed a run refused the lock never removes it, and that a missing gate or an unexpected exit code never lets a rebuild start. Two other findings:
  1. Two runs that find the same stale lock in the same instant can both take it over (`rmtree` then `_take` in weekly_gate.py: the second run's `rmtree` can delete the first run's new lock). It needs a stale lock and two starts at the same moment, for example a run by hand during a launchd tick, so the real risk is low. Suggested: bug, later.
  2. DECISIONS-FOR-JIM.md changed on this branch (in the start commit, by the lead: the API-key question moved to "Answered"). It is lead bookkeeping, not helper work, and the reviewer did not count it as a block. From now on the lead makes such changes on main, not on a slice branch.
- **Checked by the lead, not the reviewer (2026-12-19, about 01:05 local time):**
  - After the code, the suite passed and `git status` showed no tracked file changed by the run.
  - **Python 3.9:** `/usr/bin/python3 pipeline/tools/weekly_gate.py due --last 2026-12-14` printed `not due: last rebuild 2026-12-14, last Monday 2026-12-14` and exited 4. The 3.13 Python the script prefers gave the same.
  - **The real script, by hand, three times** (`pipeline/tools/weekly_local.sh --if-due` from the slice branch). Before: no rebuild process running, no lock folder, and GitHub's newest rebuild commit was "Weekly rebuild of the list (2026-12-14)". Lines from `~/Library/Logs/rtp-legendado.log`:
    1. No lock: `=== weekly rebuild starting (--if-due)` then `not due: last rebuild 2026-12-14, last Monday 2026-12-14`. Exit 0; no lock folder left behind.
    2. A planted stale lock (`pid` file holding 99999999): `removed a stale lock left by an earlier run`, then `=== weekly rebuild starting (--if-due)`, then the same `not due` line. Exit 0; no lock folder left behind.
    3. A planted held lock (a fresh, empty lock folder): `another rebuild is running; stopping`. Exit 0; the planted folder was still there, untouched. The lead then removed it.
  - Afterwards: the rebuild folder held only `repo` and `venv`; no temporary gate copy was left in `$TMPDIR`; no rebuild had started; the script's own copy of the repository was at main (7753cdc), which still holds the old script, so the Monday 21 December run uses the script it has always used.
  - **Still to check, after the Monday 21 December run:** the launchd path (the script copied to `$TMPDIR`, the gate found in the script's own copy of the repository). It goes in the brief for slice 2-04.
- **Issues opened:** #91 (bug, later: two runs starting in the same instant can both take over one stale lock), from the reviewer's first finding. Its second finding needs no issue: the lead now does its own bookkeeping on main. #75 stays open (the hourly schedule is slice 2-04).
- **Merged as:** 8e7cc5b on 2026-12-19. The suite was run once more before and after the merge: `231 passed`.
