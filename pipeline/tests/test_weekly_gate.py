"""The rules for when the Monday rebuild starts: tools/weekly_gate.py.

Tests use tmp_path only, never contact the network, and never run
tools/weekly_local.sh (they only read its text).
"""
import ast
import importlib.util
import os
import shutil
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

PIPELINE = Path(__file__).resolve().parent.parent
GATE = PIPELINE / "tools" / "weekly_gate.py"
SCRIPT = PIPELINE / "tools" / "weekly_local.sh"

DEAD_PID = 99999999  # no such process
ALIVE = lambda pid: True  # noqa: E731
GONE = lambda pid: False  # noqa: E731


@pytest.fixture
def gate():
    assert GATE.exists(), "pipeline/tools/weekly_gate.py does not exist yet"
    spec = importlib.util.spec_from_file_location("weekly_gate_under_test", GATE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_gate(*args):
    return subprocess.run(
        [sys.executable, str(GATE), *args],
        capture_output=True, text=True, timeout=60,
    )


def make_lock(lock, pid_text=None, age_hours=0.0):
    """Make a lock folder; give it a modification time of age_hours ago.

    Returns the `now` to pass in (naive local time).
    """
    lock.mkdir()
    if pid_text is not None:
        (lock / "pid").write_text(pid_text)
    now = datetime(2026, 12, 19, 12, 0, 0)
    stamp = (now - timedelta(hours=age_hours)).timestamp()
    os.utime(lock, (stamp, stamp))
    return now


# ---- 1. this week's rebuild is in: nothing to do -------------------------

def test_tuesday_with_this_weeks_monday_rebuild_is_not_due(gate):
    assert gate.is_due("2026-12-14", datetime(2026, 12, 15, 10, 0)) is False


def test_sunday_with_rebuild_from_the_monday_six_days_before_is_not_due(gate):
    assert gate.is_due("2026-12-14", datetime(2026, 12, 20, 23, 0)) is False


def test_monday_at_0859_with_last_weeks_rebuild_is_not_due(gate):
    assert gate.is_due("2026-12-07", datetime(2026, 12, 14, 8, 59)) is False


def test_a_late_rebuild_later_in_the_week_counts_as_in(gate):
    assert gate.is_due("2026-12-16", datetime(2026, 12, 17, 10, 0)) is False


# ---- 2. this week's rebuild is missing: due --------------------------------

def test_monday_at_0900_with_last_weeks_rebuild_is_due(gate):
    assert gate.is_due("2026-12-07", datetime(2026, 12, 14, 9, 0, 0)) is True


def test_wednesday_with_previous_mondays_rebuild_is_due(gate):
    assert gate.is_due("2026-12-07", datetime(2026, 12, 16, 12, 0)) is True


def test_no_rebuild_text_means_due(gate):
    now = datetime(2026, 12, 16, 12, 0)
    assert gate.is_due("", now) is True
    assert gate.is_due(None, now) is True


def test_text_that_is_not_a_date_means_due(gate):
    now = datetime(2026, 12, 16, 12, 0)
    assert gate.is_due("not-a-date", now) is True
    assert gate.is_due("2026-13-45", now) is True


def test_last_monday_on_a_monday_before_nine_is_a_week_earlier(gate):
    assert gate.last_monday(datetime(2026, 12, 14, 8, 59, 59)) == date(2026, 12, 7)


def test_last_monday_on_a_monday_at_nine_is_that_day(gate):
    assert gate.last_monday(datetime(2026, 12, 14, 9, 0, 0)) == date(2026, 12, 14)


def test_last_monday_midweek_is_that_weeks_monday(gate):
    assert gate.last_monday(datetime(2026, 12, 17, 15, 0)) == date(2026, 12, 14)
    assert gate.last_monday(datetime(2026, 12, 20, 23, 59)) == date(2026, 12, 14)


def test_last_monday_across_a_year_end(gate):
    # Friday 1 Jan 2027: that week's Monday is 28 Dec 2026
    assert gate.last_monday(datetime(2027, 1, 1, 12, 0)) == date(2026, 12, 28)
    # Monday 4 Jan 2027 before 09:00: the Monday a week earlier
    assert gate.last_monday(datetime(2027, 1, 4, 8, 0)) == date(2026, 12, 28)


# ---- 3. another run is going: held, nothing changed ------------------------

def test_a_lock_held_by_a_live_run_is_refused_and_left_untouched(gate, tmp_path):
    lock = tmp_path / "lock"
    now = make_lock(lock, "111")
    result = gate.acquire_lock(lock, 222, is_running=ALIVE, now=now)
    assert result == "held"
    assert (lock / "pid").read_text().strip() == "111"


def test_the_live_check_is_asked_about_the_pid_in_the_lock(gate, tmp_path):
    lock = tmp_path / "lock"
    now = make_lock(lock, "111")
    asked = []

    def spy(pid):
        asked.append(pid)
        return True

    gate.acquire_lock(lock, 222, is_running=spy, now=now)
    assert asked == [111]


# ---- 4. a stale lock never blocks ------------------------------------------

def test_a_free_folder_is_acquired_and_records_the_pid(gate, tmp_path):
    lock = tmp_path / "lock"
    result = gate.acquire_lock(lock, 333, is_running=GONE, now=datetime(2026, 12, 19, 12))
    assert result == "acquired"
    assert (lock / "pid").read_text().strip() == "333"


def test_a_lock_whose_process_is_gone_is_taken_over(gate, tmp_path):
    lock = tmp_path / "lock"
    now = make_lock(lock, "111")
    result = gate.acquire_lock(lock, 222, is_running=GONE, now=now)
    assert result == "took-over-stale"
    assert (lock / "pid").read_text().strip() == "222"


def test_a_pidless_lock_under_six_hours_old_is_held(gate, tmp_path):
    lock = tmp_path / "lock"
    now = make_lock(lock, None, age_hours=5.9)
    assert gate.acquire_lock(lock, 222, is_running=GONE, now=now) == "held"
    assert lock.is_dir()
    assert not (lock / "pid").exists()


def test_a_pidless_lock_six_hours_old_is_taken_over(gate, tmp_path):
    lock = tmp_path / "lock"
    now = make_lock(lock, None, age_hours=6)
    assert gate.acquire_lock(lock, 222, is_running=ALIVE, now=now) == "took-over-stale"
    assert (lock / "pid").read_text().strip() == "222"


def test_a_pidless_lock_much_older_is_taken_over(gate, tmp_path):
    lock = tmp_path / "lock"
    now = make_lock(lock, None, age_hours=48)
    assert gate.acquire_lock(lock, 222, is_running=ALIVE, now=now) == "took-over-stale"


def test_a_lock_with_a_non_number_pid_under_six_hours_is_held(gate, tmp_path):
    lock = tmp_path / "lock"
    now = make_lock(lock, "garbage", age_hours=1)
    assert gate.acquire_lock(lock, 222, is_running=GONE, now=now) == "held"
    assert (lock / "pid").read_text() == "garbage"


def test_a_lock_with_a_non_number_pid_six_hours_old_is_taken_over(gate, tmp_path):
    lock = tmp_path / "lock"
    now = make_lock(lock, "garbage", age_hours=6)
    assert gate.acquire_lock(lock, 222, is_running=ALIVE, now=now) == "took-over-stale"
    assert (lock / "pid").read_text().strip() == "222"


# ---- 5. a failed run does not block the next -------------------------------

def test_after_a_run_that_failed_cleanly_the_next_run_acquires(gate, tmp_path):
    lock = tmp_path / "lock"
    now = datetime(2026, 12, 16, 12, 0)
    assert gate.acquire_lock(lock, 100, is_running=ALIVE, now=now) == "acquired"
    gate.release_lock(lock, 100)
    assert gate.acquire_lock(lock, 200, is_running=ALIVE, now=now) == "acquired"
    # no new rebuild was made, so it is still due
    assert gate.is_due("2026-12-07", now) is True


def test_after_a_run_that_died_the_next_run_takes_over(gate, tmp_path):
    lock = tmp_path / "lock"
    now = datetime(2026, 12, 16, 12, 0)
    assert gate.acquire_lock(lock, 100, is_running=ALIVE, now=now) == "acquired"
    # run 100 is killed: no release; its process is gone
    assert gate.acquire_lock(lock, 200, is_running=GONE, now=now) == "took-over-stale"
    assert (lock / "pid").read_text().strip() == "200"
    assert gate.is_due("2026-12-07", now) is True


def test_while_run_a_is_alive_run_b_is_refused(gate, tmp_path):
    lock = tmp_path / "lock"
    now = datetime(2026, 12, 16, 12, 0)
    assert gate.acquire_lock(lock, 100, is_running=ALIVE, now=now) == "acquired"
    assert gate.acquire_lock(lock, 200, is_running=ALIVE, now=now) == "held"
    assert (lock / "pid").read_text().strip() == "100"


# ---- 6. release only for the holder ----------------------------------------

def test_release_removes_the_lock_for_the_pid_that_holds_it(gate, tmp_path):
    lock = tmp_path / "lock"
    make_lock(lock, "111")
    gate.release_lock(lock, 111)
    assert not lock.exists()


def test_release_with_another_pid_leaves_the_lock_alone(gate, tmp_path):
    lock = tmp_path / "lock"
    make_lock(lock, "111")
    gate.release_lock(lock, 222)
    assert (lock / "pid").read_text().strip() == "111"


def test_release_with_no_lock_does_nothing_and_raises_nothing(gate, tmp_path):
    lock = tmp_path / "lock"
    gate.release_lock(lock, 111)
    assert not lock.exists()


# ---- 7. the default "is it running" check ----------------------------------

def test_default_is_running_is_false_for_a_pid_that_does_not_exist(gate, tmp_path):
    # With no is_running given, a lock whose pid cannot exist is stale.
    lock = tmp_path / "lock"
    make_lock(lock, str(DEAD_PID))
    assert gate.acquire_lock(lock, 222) == "took-over-stale"


def test_default_is_running_is_false_for_a_live_process_that_is_not_a_rebuild(gate, tmp_path):
    # The test's own process is alive but is pytest, not a rebuild.
    lock = tmp_path / "lock"
    make_lock(lock, str(os.getpid()))
    assert gate.acquire_lock(lock, 222) == "took-over-stale"


# ---- 8. the command line ----------------------------------------------------

def test_cli_lock_on_a_free_folder_acquires(tmp_path):
    lock = tmp_path / "lock"
    r = run_gate("lock", "--dir", str(lock), "--pid", "4242")
    assert r.returncode == 0
    assert r.stdout.strip() == "acquired"
    assert (lock / "pid").read_text().strip() == "4242"


def test_cli_lock_on_a_held_lock_exits_3(tmp_path):
    lock = tmp_path / "lock"
    lock.mkdir()  # fresh, no pid file: held for 6 hours
    r = run_gate("lock", "--dir", str(lock), "--pid", "4242")
    assert r.returncode == 3
    assert r.stdout.strip() == "held"
    assert lock.is_dir()


def test_cli_lock_on_a_stale_lock_takes_it_over(tmp_path):
    lock = tmp_path / "lock"
    lock.mkdir()
    (lock / "pid").write_text(str(DEAD_PID))
    r = run_gate("lock", "--dir", str(lock), "--pid", "4242")
    assert r.returncode == 0
    assert r.stdout.strip() == "took-over-stale"
    assert (lock / "pid").read_text().strip() == "4242"


def test_cli_due_with_no_last_rebuild_is_due(tmp_path):
    r = run_gate("due", "--last", "")
    assert r.returncode == 0
    assert r.stdout.strip().startswith("due: last rebuild never")


def test_cli_due_with_todays_date_is_not_due(tmp_path):
    r = run_gate("due", "--last", date.today().isoformat())
    assert r.returncode == 4
    assert r.stdout.strip().startswith("not due:")


def test_cli_release_exits_0_and_removes_the_lock(tmp_path):
    lock = tmp_path / "lock"
    lock.mkdir()
    (lock / "pid").write_text("4242")
    r = run_gate("release", "--dir", str(lock), "--pid", "4242")
    assert r.returncode == 0
    assert not lock.exists()


def test_cli_missing_argument_never_exits_with_an_answer_code(tmp_path):
    assert GATE.exists(), "pipeline/tools/weekly_gate.py does not exist yet"
    for args in (["lock", "--dir", str(tmp_path / "lock")], ["due"], []):
        r = run_gate(*args)
        assert r.returncode not in (0, 3, 4), args


# ---- 9. standard library only, Python 3.9 syntax ---------------------------

def test_gate_file_is_python_39_syntax_and_standard_library_only():
    assert GATE.exists(), "pipeline/tools/weekly_gate.py does not exist yet"
    tree = ast.parse(GATE.read_text(), feature_version=(3, 9))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0, "relative import"
            names.add((node.module or "").split(".")[0])
    assert names, "expected some imports"
    outside = names - set(sys.stdlib_module_names)
    assert not outside, f"imports outside the standard library: {outside}"


# ---- 10. the shell script's text (read only, never run) --------------------

def test_script_uses_the_gate_for_lock_due_and_release():
    text = SCRIPT.read_text()
    assert "weekly_gate" in text
    for word in (" lock ", " due ", " release "):
        assert word in text, f"script never calls the gate with{word!r}"


def test_script_no_longer_has_its_own_lock_or_date_arithmetic():
    text = SCRIPT.read_text()
    assert 'mkdir "$LOCK"' not in text
    assert 'rmdir "$LOCK"' not in text
    assert 'date -v-"${back}"d' not in text


def test_script_has_no_shell_syntax_error():
    bash = shutil.which("bash")
    if bash is None:
        pytest.skip("bash is not installed")
    r = subprocess.run([bash, "-n", str(SCRIPT)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
