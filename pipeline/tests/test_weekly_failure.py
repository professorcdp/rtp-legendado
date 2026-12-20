"""The "turn off the VPN" notification and one failure report a week (#76).

Covers tools/weekly_gate.py (failure_kind, notification_for, should_report,
mark_reported and the failure / report-check / report-done commands) and the
text of tools/weekly_local.sh.

Tests use tmp_path only, never contact the network, never run
tools/weekly_local.sh (they only read its text) and never run osascript.
"""
import ast
import importlib.util
import re
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path

import pytest

PIPELINE = Path(__file__).resolve().parent.parent
GATE = PIPELINE / "tools" / "weekly_gate.py"
SCRIPT = PIPELINE / "tools" / "weekly_local.sh"
STEP01 = PIPELINE / "step01_catalogue.py"

ANSWER_CODES = {0, 3, 4, 5, 6}
OTHER_TEXT = "RTP list rebuild failed, see log"


@pytest.fixture
def gate():
    assert GATE.exists(), "pipeline/tools/weekly_gate.py does not exist yet"
    spec = importlib.util.spec_from_file_location("weekly_gate_failure_test", GATE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_gate(*args):
    return subprocess.run(
        [sys.executable, str(GATE), *args],
        capture_output=True, text=True, timeout=60,
    )


def blocked_text():
    """The real BLOCKED text, read from step01_catalogue.py's source."""
    m = re.search(r'^BLOCKED\s*=\s*(".*")\s*$', STEP01.read_text(), re.M)
    assert m, "BLOCKED not found in step01_catalogue.py"
    return ast.literal_eval(m.group(1))


def bot_output(kind="challenge"):
    blocked = blocked_text()
    if kind == "challenge":
        stop = f"{blocked} (series, page 1: 'Client Challenge')"
    else:
        stop = f"{blocked}: 0 items in every category"
    return (
        "running the pipeline\n"
        "step 'catalogue' starting\n"
        "fetching https://www.rtp.pt/play/ ...\n"
        f"{stop}\n"
        "step 'catalogue' failed with exit code 1\n"
    )


OTHER_OUTPUT = (
    "step 'catalogue' ok\n"
    "Traceback (most recent call last):\n"
    '  File "step06_translate.py", line 10, in <module>\n'
    "KeyError: 'x'\n"
    "step 'translate' failed with exit code 1\n"
)

# 2026-12-21 is a Monday.
MON = datetime(2026, 12, 21, 9, 0, 0)
MON_DATE = "2026-12-21"


# ---- 1. a bot-check failure produces the VPN message ----------------------

def test_bot_check_page_message_is_recognised(gate):
    assert gate.failure_kind(bot_output("challenge")) == "bot-check"


def test_bot_check_empty_catalogue_message_is_recognised(gate):
    assert gate.failure_kind(bot_output("empty")) == "bot-check"


def test_bot_check_notification_is_the_vpn_message(gate):
    assert gate.notification_for("bot-check") == gate.VPN_MESSAGE


def test_vpn_message_mentions_vpn_and_is_safe_for_applescript(gate):
    assert "VPN" in gate.VPN_MESSAGE
    assert '"' not in gate.VPN_MESSAGE
    assert "\\" not in gate.VPN_MESSAGE
    assert gate.VPN_MESSAGE == (
        "RTP showed its bot check. Turn off the VPN; the rebuild will try again."
    )


# ---- 2. other failures do not ---------------------------------------------

def test_a_different_failing_step_is_not_a_bot_check(gate):
    assert gate.failure_kind(OTHER_OUTPUT) == "other"


def test_empty_output_is_not_a_bot_check(gate):
    assert gate.failure_kind("") == "other"


def test_no_output_at_all_is_not_a_bot_check(gate):
    assert gate.failure_kind(None) == "other"


def test_other_failure_notification_is_the_plain_one(gate):
    assert gate.notification_for("other") == OTHER_TEXT
    assert gate.notification_for("anything else") == OTHER_TEXT


# ---- 3. the marker cannot drift -------------------------------------------

def test_gate_marker_equals_step01_blocked_text(gate):
    assert gate.BOT_CHECK_MARKER == blocked_text()
    assert gate.BOT_CHECK_MARKER == "RTP returned an empty catalog or a bot-check page"


# ---- 4. the first failure of a week is reported ---------------------------

@pytest.mark.parametrize("text", [None, "", "   \n", "not a date", "2026-13-45"])
def test_no_usable_state_means_report(gate, text):
    assert gate.should_report(text, datetime(2026, 12, 23, 10, 0)) is True


def test_a_report_from_the_week_before_means_report(gate):
    # now is Wed 2026-12-23; this week's Monday is 12-21, the week before 12-14
    assert gate.should_report("2026-12-14", datetime(2026, 12, 23, 10, 0)) is True


def test_monday_at_nine_starts_a_new_week_so_report_again(gate):
    assert gate.should_report("2026-12-14", MON) is True


# ---- 5. later failures that week are not ----------------------------------

def test_same_week_tuesday_is_log_only(gate):
    assert gate.should_report(MON_DATE, datetime(2026, 12, 22, 10, 0)) is False


def test_same_week_following_sunday_is_log_only(gate):
    assert gate.should_report(MON_DATE, datetime(2026, 12, 27, 23, 59)) is False


def test_next_monday_before_nine_is_still_the_old_week(gate):
    assert gate.should_report(MON_DATE, datetime(2026, 12, 28, 8, 59)) is False


def test_state_with_trailing_newline_still_counts(gate):
    assert gate.should_report(MON_DATE + "\n", datetime(2026, 12, 22, 10, 0)) is False


# ---- 6. mark_reported -----------------------------------------------------

def test_mark_reported_writes_this_weeks_monday(gate, tmp_path):
    state = tmp_path / "failure-reported"
    now = datetime(2026, 12, 23, 15, 30)
    gate.mark_reported(state, now)
    text = state.read_text().strip()
    assert text == MON_DATE
    assert gate.should_report(state.read_text(), now) is False


def test_mark_reported_replaces_an_older_date(gate, tmp_path):
    state = tmp_path / "failure-reported"
    state.write_text("2026-12-07\n")
    gate.mark_reported(state, datetime(2026, 12, 23, 15, 30))
    assert state.read_text().strip() == MON_DATE


# ---- 7. a sequence end to end ---------------------------------------------

def test_a_week_of_failures_reports_once_then_again_next_monday(gate, tmp_path):
    state = tmp_path / "failure-reported"

    def read():
        return state.read_text() if state.exists() else None

    first = datetime(2026, 12, 21, 9, 5)
    assert gate.should_report(read(), first) is True       # no state file
    gate.mark_reported(state, first)
    assert gate.should_report(read(), datetime(2026, 12, 21, 10, 5)) is False  # next hour
    assert gate.should_report(read(), datetime(2026, 12, 25, 3, 0)) is False
    assert gate.should_report(read(), datetime(2026, 12, 28, 9, 0)) is True    # new Monday


# ---- 8. the command line --------------------------------------------------

def test_cli_failure_on_bot_check_output_exits_5_with_the_vpn_message(gate, tmp_path):
    out = tmp_path / "pipeline.out"
    out.write_text(bot_output("challenge"))
    r = run_gate("failure", "--output", str(out))
    assert r.returncode == 5, r.stderr
    assert gate.VPN_MESSAGE in r.stdout


def test_cli_failure_on_empty_catalogue_output_exits_5(tmp_path):
    out = tmp_path / "pipeline.out"
    out.write_text(bot_output("empty"))
    assert run_gate("failure", "--output", str(out)).returncode == 5


def test_cli_failure_on_other_output_exits_0_and_prints_other(tmp_path):
    out = tmp_path / "pipeline.out"
    out.write_text(OTHER_OUTPUT)
    r = run_gate("failure", "--output", str(out))
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "other"


def test_cli_failure_survives_an_odd_byte(tmp_path):
    out = tmp_path / "pipeline.out"
    out.write_bytes(b"caf\xe9 \xff\xfe\n" + bot_output("challenge").encode())
    assert run_gate("failure", "--output", str(out)).returncode == 5


def test_cli_failure_on_a_missing_file_is_never_an_answer_code(tmp_path):
    # first prove the command exists, so this cannot pass by being unknown
    good = tmp_path / "pipeline.out"
    good.write_text(bot_output("challenge"))
    assert run_gate("failure", "--output", str(good)).returncode == 5
    r = run_gate("failure", "--output", str(tmp_path / "nope.out"))
    assert r.returncode in (1, 2), r.returncode


def test_cli_report_check_then_done_then_check(tmp_path):
    state = tmp_path / "failure-reported"
    r = run_gate("report-check", "--state", str(state))
    assert (r.returncode, r.stdout.strip()) == (0, "report"), r.stderr
    r = run_gate("report-done", "--state", str(state))
    assert r.returncode == 0, r.stderr
    r = run_gate("report-check", "--state", str(state))
    assert (r.returncode, r.stdout.strip()) == (6, "log-only")
    text = state.read_text().strip()
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", text)
    assert date.fromisoformat(text).weekday() == 0  # a Monday


def test_cli_missing_argument_is_never_an_answer_code(tmp_path):
    # first prove the commands exist, so this cannot pass by being unknown
    state = tmp_path / "failure-reported"
    assert run_gate("report-check", "--state", str(state)).returncode == 0
    for cmd in ("failure", "report-check", "report-done"):
        r = run_gate(cmd)
        assert r.returncode in (1, 2), (cmd, r.returncode)
    assert not state.exists()


# ---- 9. still standard library only ---------------------------------------

def test_gate_new_code_still_standard_library_only():
    src = GATE.read_text()
    assert "def failure_kind" in src, "failure_kind not written yet"
    stdlib = set(sys.stdlib_module_names) if hasattr(sys, "stdlib_module_names") else None
    for node in ast.walk(ast.parse(src)):
        names = []
        if isinstance(node, ast.Import):
            names = [a.name.split(".")[0] for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            names = [node.module.split(".")[0]]
        for n in names:
            if stdlib is not None:
                assert n in stdlib, f"{n} is not standard library"


# ---- 10. the script's text ------------------------------------------------

def test_script_calls_the_gate_for_failure_and_the_weekly_report():
    text = SCRIPT.read_text()
    assert re.search(r'"\$GATE"\s+failure\b', text)
    assert re.search(r'"\$GATE"\s+report-check\b', text)
    assert re.search(r'"\$GATE"\s+report-done\b', text)


def test_script_keeps_a_copy_of_the_pipeline_output():
    text = SCRIPT.read_text()
    assert "pipeline.out" in text
    assert "failure-reported" in text
