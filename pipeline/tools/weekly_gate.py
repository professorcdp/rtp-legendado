#!/usr/bin/env python3
"""The rules for when the Monday rebuild on Jim's Mac starts (issue #75).

Used by weekly_local.sh. Standard library only, and it must run on Python 3.9
(the Mac's /usr/bin/python3). It never touches the network.

  weekly_gate.py lock --dir DIR --pid PID     exit 0 "acquired"/"took-over-stale", 3 "held"
  weekly_gate.py due --last TEXT              exit 0 due, 4 not due
  weekly_gate.py release --dir DIR --pid PID  exit 0

Any bad argument or unexpected error exits 2 or 1, never 0, 3 or 4.
"""
import argparse
import shutil
import subprocess
import sys
from datetime import datetime, timedelta

STALE_AFTER = timedelta(hours=6)  # a lock folder with no usable pid file
RUN_MARKERS = ("rtp-legendado-weekly", "weekly_local")


def last_monday(now):
    """The most recent Monday whose 09:00 has been reached, as a date."""
    back = now.weekday()
    if back == 0 and now.hour < 9:
        back = 7
    return now.date() - timedelta(days=back)


def is_due(last_rebuild, now):
    """False only when last_rebuild is a valid date on or after last_monday(now)."""
    if not last_rebuild:
        return True
    try:
        last = datetime.strptime(str(last_rebuild).strip(), "%Y-%m-%d").date()
    except ValueError:
        return True
    return last < last_monday(now)


def default_is_running(pid):
    """True only if the process exists and its command line is a rebuild run."""
    try:
        out = subprocess.run(
            ["ps", "-p", str(int(pid)), "-o", "command="],
            capture_output=True, text=True, timeout=30,
        )
    except (OSError, ValueError):
        return False
    if out.returncode != 0:
        return False
    return any(marker in out.stdout for marker in RUN_MARKERS)


def _read_pid(lock_dir):
    try:
        return int((lock_dir / "pid").read_text().strip())
    except (OSError, ValueError):
        return None


def _take(lock_dir, pid):
    """mkdir is the atomic step; False if someone else made the folder first."""
    try:
        lock_dir.mkdir()
    except FileExistsError:
        return False
    (lock_dir / "pid").write_text(str(pid))
    return True


def acquire_lock(lock_dir, pid, is_running=default_is_running, now=None):
    from pathlib import Path
    lock_dir = Path(lock_dir)
    now = now or datetime.now()
    if _take(lock_dir, pid):
        return "acquired"

    holder = _read_pid(lock_dir)
    if holder is not None:
        stale = not is_running(holder)
    else:
        try:
            age = now - datetime.fromtimestamp(lock_dir.stat().st_mtime)
        except FileNotFoundError:
            # released between our mkdir and now: try once more
            return "acquired" if _take(lock_dir, pid) else "held"
        stale = age >= STALE_AFTER
    if not stale:
        return "held"

    shutil.rmtree(lock_dir, ignore_errors=True)
    if _take(lock_dir, pid):
        return "took-over-stale"
    return "held"  # another run took it first


def release_lock(lock_dir, pid):
    from pathlib import Path
    lock_dir = Path(lock_dir)
    if _read_pid(lock_dir) == int(pid):
        shutil.rmtree(lock_dir, ignore_errors=True)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("lock", "release"):
        s = sub.add_parser(name)
        s.add_argument("--dir", required=True)
        s.add_argument("--pid", required=True, type=int)
    d = sub.add_parser("due")
    d.add_argument("--last", required=True)
    args = p.parse_args(argv)

    if args.cmd == "lock":
        result = acquire_lock(args.dir, args.pid)
        print(result)
        return 3 if result == "held" else 0
    if args.cmd == "release":
        release_lock(args.dir, args.pid)
        return 0
    now = datetime.now()
    monday = last_monday(now).isoformat()
    if is_due(args.last, now):
        print("due: last rebuild %s, last Monday %s" % (args.last or "never", monday))
        return 0
    print("not due: last rebuild %s, last Monday %s" % (args.last, monday))
    return 4


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001 - the shell must see "could not decide"
        print("weekly_gate error: %r" % (e,), file=sys.stderr)
        sys.exit(1)
