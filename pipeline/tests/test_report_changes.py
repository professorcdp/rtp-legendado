"""The weekly change report: a row with no programme id never matches another row (#29)."""
import json
import sys

import pytest

import report_changes as rc

NOID = "https://www.rtp.pt/play/"


def url(p):
    return f"https://www.rtp.pt/play/p{p}/some-title"


def row(n, u, more=(), pt=0, s="docs"):
    return {"s": s, "n": n, "u": u, "x": f"description of {n}", "ne": n + " (en)", "xe": "english description",
            "more": [{"u": m} for m in more], "pt": pt}


# --- pid and pids ----------------------------------------------------------------------

def test_pids_of_a_row_without_an_id_in_its_main_link_uses_the_id_in_more():
    assert rc.pids(row("A", NOID, more=[url(123)])) == {"123"}


def test_pids_of_a_row_with_no_id_in_any_link_is_empty():
    assert rc.pids(row("A", NOID, more=[NOID + "other"])) == set()
    assert rc.pids(row("B", NOID)) == set()


def test_pids_reads_a_zigzag_link():
    assert rc.pids(row("A", "https://www.rtp.pt/play/zigzag/p55/x")) == {"55"}


def test_pid_of_a_link_without_an_id_is_still_a_question_mark_for_display():
    assert rc.pid("https://www.rtp.pt/play/") == "?"


# --- match -----------------------------------------------------------------------------

def test_two_rows_without_ids_do_not_match_two_other_rows_without_ids():
    rows = [row("A", NOID + "a"), row("B", NOID + "b")]
    others = [row("C", NOID + "c"), row("D", NOID + "d")]
    assert rc.match(rows, others) == {}
    assert rc.match(others, rows) == {}


def test_match_pairs_rows_that_share_the_main_id():
    rows = [row("A", url(1)), row("B", url(2))]
    others = [row("B old", url(2)), row("A old", url(1))]
    got = rc.match(rows, others)
    assert got == {0: others[1], 1: others[0]}


def test_match_pairs_rows_through_a_merged_season_on_either_side():
    new = [row("New", url(1), more=[url(9)])]
    old = [row("Old", url(9))]
    assert rc.match(new, old) == {0: old[0]}
    assert rc.match(old, new) == {0: new[0]}


def test_a_row_without_a_main_id_matches_through_its_more_link():
    new = [row("New", NOID, more=[url(123)])]
    old = [row("Old", url(123))]
    assert rc.match(new, old) == {0: old[0]}
    assert rc.match(old, new) == {0: new[0]}


# --- main() ----------------------------------------------------------------------------

@pytest.fixture
def env(tmp_path, monkeypatch):
    data = tmp_path / "data"
    data.mkdir()
    monkeypatch.setattr(rc, "DATA", data)
    return data, tmp_path


def base_rows(n=4):
    return [row(f"Show {i}", url(100 + i), pt=1 if i == 0 else 0) for i in range(n)]


def run(env, monkeypatch, capsys, new, old):
    data, tmp = env
    (data / "dataset.json").write_text(json.dumps(new), encoding="utf-8")
    prev = tmp / "previous.json"
    prev.write_text(json.dumps(old), encoding="utf-8")
    out = tmp / "changes.md"
    monkeypatch.setattr(sys, "argv", ["report_changes.py", str(prev), "--out", str(out)])
    rc.main()
    cap = capsys.readouterr()
    return out.read_text(encoding="utf-8"), cap.err, cap.out


def section(md, heading):
    """The text under a '### heading' up to the next '###'."""
    parts = md.split("### ")
    return next((p for p in parts if p.startswith(heading)), "")


def test_without_a_reviewed_list_a_new_row_and_an_old_row_without_ids_are_added_and_removed_not_renamed(env, monkeypatch, capsys):
    old = base_rows() + [row("Old no-id", NOID + "old")]
    new = base_rows() + [row("New no-id", NOID + "new")]
    md, err, out = run(env, monkeypatch, capsys, new, old)
    assert "1 added, 1 removed, 0 removed by RTP, 0 renamed" in err
    assert "New no-id" in section(md, "Added")
    assert "Old no-id" in section(md, "Removed (1)")
    assert "- renamed:" not in md
    assert "changed=true" in out


def test_a_new_row_without_an_id_is_added_even_if_the_reviewed_list_holds_a_question_mark(env, monkeypatch, capsys):
    data, _ = env
    (data / "reviewed.json").write_text(json.dumps({"pids": ["?"] + [str(100 + i) for i in range(4)]}), encoding="utf-8")
    rows = base_rows()
    md, err, out = run(env, monkeypatch, capsys, rows + [row("New no-id", NOID + "new")], rows)
    assert "New no-id" in section(md, "Added")
    assert "1 added" in err


def test_an_old_row_without_an_id_is_not_removed_by_rtp_because_a_pulled_row_also_has_no_id(env, monkeypatch, capsys):
    data, _ = env
    (data / "pulled.json").write_text(json.dumps([row("Pulled no-id", NOID + "pulled")]), encoding="utf-8")
    rows = base_rows()
    md, err, out = run(env, monkeypatch, capsys, rows, rows + [row("Old no-id", NOID + "old")])
    assert "Old no-id" in section(md, "Removed (1)")
    assert "0 removed by RTP" in err
    assert "Removed by RTP" not in md


# --- behaviour that must not change (rows that all have ids; may pass already) --------------

def test_same_id_with_a_new_title_is_renamed_and_changes_nothing_else(env, monkeypatch, capsys):
    old = base_rows()
    new = base_rows()
    new[2] = row("Show 2 new title", url(102))
    md, err, out = run(env, monkeypatch, capsys, new, old)
    assert "0 added, 0 removed, 0 removed by RTP, 1 renamed" in err
    assert "- renamed: **Show 2** → **Show 2 new title**" in md
    assert "changed=false" in out


def test_a_new_id_is_added_and_a_missing_id_is_removed(env, monkeypatch, capsys):
    old = base_rows()
    new = base_rows()[:3] + [row("Brand new", url(900))]
    md, err, out = run(env, monkeypatch, capsys, new, old)
    assert "1 added, 1 removed, 0 removed by RTP, 0 renamed" in err
    assert "Brand new" in section(md, "Added")
    assert "Show 3" in section(md, "Removed (1)")
    assert "changed=true" in out


def test_a_gone_row_whose_id_is_in_the_pulled_list_is_removed_by_rtp(env, monkeypatch, capsys):
    data, _ = env
    (data / "pulled.json").write_text(json.dumps([row("Show 3", url(103))]), encoding="utf-8")
    old = base_rows()
    new = base_rows()[:3]
    md, err, out = run(env, monkeypatch, capsys, new, old)
    assert "0 removed, 1 removed by RTP" in err
    assert "Show 3" in section(md, "Removed by RTP")
    assert "changed=true" in out
