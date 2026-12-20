#!/usr/bin/env python3
"""The rules for when the Monday rebuild on Jim's Mac starts (issue #75).

Used by weekly_local.sh. Standard library only, and it must run on Python 3.9
(the Mac's /usr/bin/python3). It never touches the network.

  weekly_gate.py lock --dir DIR --pid PID     exit 0 "acquired"/"took-over-stale", 3 "held"
  weekly_gate.py due --last TEXT              exit 0 due, 4 not due
  weekly_gate.py release --dir DIR --pid PID  exit 0

  weekly_gate.py failure --output FILE        exit 5 + VPN message on a bot check, else 0 "other"
  weekly_gate.py report-check --state FILE    exit 0 "report", 6 "log-only" (already reported this week)
  weekly_gate.py report-done --state FILE     exit 0

Any bad argument or unexpected error exits 2 or 1, never 0, 3, 4, 5 or 6.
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


BOT_CHECK_MARKER = "RTP returned an empty catalog or a bot-check page"  # same as BLOCKED in step01_catalogue.py
VPN_MESSAGE = "RTP showed its bot check. Turn off the VPN; the rebuild will try again."
OTHER_MESSAGE = "RTP list rebuild failed, see log"


def failure_kind(text):
    """"bot-check" when the pipeline output holds RTP's bot-check message, else "other"."""
    if text and BOT_CHECK_MARKER in text:
        return "bot-check"
    return "other"


def notification_for(kind):
    return VPN_MESSAGE if kind == "bot-check" else OTHER_MESSAGE


def should_report(state_text, now):
    """False only when state_text is a valid date on or after last_monday(now)."""
    if not state_text or not str(state_text).strip():
        return True
    try:
        last = datetime.strptime(str(state_text).strip(), "%Y-%m-%d").date()
    except ValueError:
        return True
    return last < last_monday(now)


def mark_reported(state_file, now):
    from pathlib import Path
    Path(state_file).write_text(last_monday(now).isoformat() + "\n")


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
    f = sub.add_parser("failure")
    f.add_argument("--output", required=True)
    for name in ("report-check", "report-done"):
        s = sub.add_parser(name)
        s.add_argument("--state", required=True)
    args = p.parse_args(argv)

    if args.cmd == "failure":
        with open(args.output, "rb") as fh:
            text = fh.read().decode("utf-8", errors="replace")
        if failure_kind(text) == "bot-check":
            print(notification_for("bot-check"))
            return 5
        print("other")
        return 0
    if args.cmd == "report-check":
        try:
            with open(args.state, "rb") as fh:
                state = fh.read().decode("utf-8", errors="replace")
        except FileNotFoundError:
            state = None
        if should_report(state, datetime.now()):
            print("report")
            return 0
        print("log-only")
        return 6
    if args.cmd == "report-done":
        mark_reported(args.state, datetime.now())
        return 0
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
