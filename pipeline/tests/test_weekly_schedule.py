"""The hourly start of the Mac's rebuild job (slice 2-05, issue #75).

Reads tools/com.professorcdp.rtp-legendado.weekly.plist and the text of
tools/weekly_local.sh. Never runs weekly_local.sh (only `bash -n`), never
contacts the network and never touches ~/Library.
"""
import plistlib
import re
import shutil
import subprocess
from pathlib import Path

import pytest

PIPELINE = Path(__file__).resolve().parent.parent
PLIST = PIPELINE / "tools" / "com.professorcdp.rtp-legendado.weekly.plist"
SCRIPT = PIPELINE / "tools" / "weekly_local.sh"


def _plist():
    with open(PLIST, "rb") as f:
        return plistlib.load(f)


def _code_lines():
    """The script's lines with comment-only lines and blank lines removed."""
    return [ln for ln in SCRIPT.read_text().splitlines()
            if ln.strip() and not ln.lstrip().startswith("#")]


def _index(lines, needle, start=0):
    for i in range(start, len(lines)):
        if needle in lines[i]:
            return i
    return None


def _first_due(lines):
    i = _index(lines, "due --last")
    assert i is not None, "the script never calls the gate with 'due --last'"
    return i


def _after_gate_copy_block(lines):
    """Index of the line after the block that copies the gate (if [ -z "$GATE" ] ... fi)."""
    start = next(i for i, ln in enumerate(lines) if ln.lstrip().startswith('if [ -z "$GATE"'))
    end = next(i for i in range(start, len(lines)) if lines[i].strip() == "fi")
    return end + 1


# ---- 1. the schedule file --------------------------------------------------

def test_schedule_starts_every_hour_on_the_hour():
    assert _plist()["StartCalendarInterval"] == {"Minute": 0}


def test_schedule_does_not_use_start_interval():
    assert "StartInterval" not in _plist()


def test_schedule_still_runs_at_login():
    assert _plist()["RunAtLoad"] is True


def test_schedule_keeps_its_label():
    assert _plist()["Label"] == "com.professorcdp.rtp-legendado.weekly"


def test_schedule_still_copies_the_script_and_runs_it_with_if_due():
    args = _plist()["ProgramArguments"]
    last = args[-1]
    assert "weekly_local.sh" in last
    assert last.startswith("cp ")
    assert last.rstrip().endswith("--if-due")


def test_schedule_logs_go_to_the_rebuild_log():
    p = _plist()
    for key in ("StandardOutPath", "StandardErrorPath"):
        assert p[key].endswith("Library/Logs/rtp-legendado.log"), key


# ---- 2-5. the early, quiet "not due" answer ---------------------------------

def test_the_due_question_is_asked_before_the_lock_is_taken():
    lines = _code_lines()
    due = _first_due(lines)
    lock = _index(lines, "lock --dir")
    assert lock is not None
    assert due < lock, "the first 'due --last' call must come before 'lock --dir'"


def test_the_early_due_answer_reads_the_clone_without_fetching():
    lines = _code_lines()
    due = _first_due(lines)
    before = "\n".join(lines[:due])
    assert re.search(r'git -C "\$CLONE" log\b.*origin/main', before), \
        'no `git -C "$CLONE" log ... origin/main` before the first due call'
    assert "Weekly rebuild of the list (" in before


def test_nothing_with_side_effects_happens_before_the_early_answer():
    lines = _code_lines()
    due = _first_due(lines)
    # The block that copies the gate may show its own failure notice; it is above the answer
    # by design and is not part of "doing work".
    start = next(i for i, ln in enumerate(lines) if ln.lstrip().startswith('if [ -z "$GATE"'))
    end = _after_gate_copy_block(lines)
    before = [ln for i, ln in enumerate(lines[:due]) if not (start <= i < end)]
    before = [ln for ln in before if not ln.lstrip().startswith("notify()")]
    text = "\n".join(before)
    for bad in (r"\bcaffeinate\b", r"\bwait_net\b", r"\bnet_ok\b", r"git fetch", r"git reset",
                r"git clone", r"\bgh\s", r"\bnotify\s"):
        assert not re.search(bad, text), f"{bad!r} appears before the early 'not due' answer"


def test_the_early_answer_comes_before_the_starting_line_and_the_lock():
    lines = _code_lines()
    due = _first_due(lines)
    starting = _index(lines, "=== weekly rebuild starting")
    assert starting is not None and due < starting


def test_the_script_still_checks_again_after_the_fetch():
    lines = _code_lines()
    fetch = _index(lines, "git fetch")
    assert fetch is not None
    again = _index(lines, "due --last", fetch)
    assert again is not None, "no 'due --last' call after the 'git fetch' line"
    assert again > fetch


def test_the_early_answer_only_applies_to_if_due_and_an_existing_clone():
    lines = _code_lines()
    seg = "\n".join(lines[_after_gate_copy_block(lines):_index(lines, "lock --dir")])
    assert re.search(r'--if-due', seg), "early answer is not conditional on --if-due"
    assert re.search(r'\$\{?1[:\-}]?.*--if-due|--if-due.*\$\{?1', seg), \
        "the --if-due test does not look at the first argument"
    assert '$CLONE/.git' in seg, "early answer does not require $CLONE/.git"


def test_the_early_answer_exits_0_only_when_the_gate_says_4_and_cleans_up():
    lines = _code_lines()
    seg = "\n".join(lines[_after_gate_copy_block(lines):_index(lines, "lock --dir")])
    four = re.search(r'(^|\s)4\)|-eq 4\b|== *4\b|= *"?4"?', seg)
    assert four, "early answer does not look for the gate's exit code 4"
    after_four = seg[four.end():]
    assert re.search(r'\bsay\b', after_four), "the gate's line is not logged with say"
    rm = after_four.find('rm -f "$GATE"')
    ex = after_four.find("exit 0")
    assert rm != -1, 'the gate copy is not removed ("rm -f \\"$GATE\\"") on the not-due path'
    assert ex != -1, "the not-due path does not exit 0"
    assert rm < ex, "the gate copy must be removed before exiting"
    assert "exit 1" not in after_four.split("exit 0")[0]


def test_the_early_answer_leaves_other_answers_to_the_normal_path():
    lines = _code_lines()
    seg = "\n".join(lines[_after_gate_copy_block(lines):_index(lines, "lock --dir")])
    # exactly one exit 0 and no fail/exit 1 in the early block: due or error just carries on
    assert seg.count("exit 0") == 1
    assert "exit 1" not in seg
    assert not re.search(r'\bfail\b', seg)


# ---- 6. syntax ---------------------------------------------------------------

def test_script_still_has_no_shell_syntax_error():
    bash = shutil.which("bash")
    if bash is None:
        pytest.skip("bash is not installed")
    r = subprocess.run([bash, "-n", str(SCRIPT)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
