"""The weekly review issue marks titles that step 5e placed automatically (#95, decision 0015)."""
import json
import re
import sys

import pytest

import report_changes as rc


def url(p):
    return f"https://www.rtp.pt/play/p{p}/some-title"


def row(n, p, s="series", **extra):
    r = {"s": s, "n": n, "u": url(p), "x": f"description of {n}", "ne": n + " (en)",
         "xe": "english description", "more": [], "pt": 1}
    r.update(extra)
    return r


@pytest.fixture
def env(tmp_path, monkeypatch):
    data = tmp_path / "data"
    data.mkdir()
    monkeypatch.setattr(rc, "DATA", data)
    (data / "reviewed.json").write_text(json.dumps({"pids": ["101", "102", "103", "104"]}), encoding="utf-8")
    return data, tmp_path


def base():
    return [row(f"Old {i}", 101 + i) for i in range(4)]


def report(env, monkeypatch, capsys, extra):
    data, tmp = env
    old = base()
    (data / "dataset.json").write_text(json.dumps(old + extra), encoding="utf-8")
    prev = tmp / "previous.json"
    prev.write_text(json.dumps(old), encoding="utf-8")
    out = tmp / "changes.md"
    monkeypatch.setattr(sys, "argv", ["report_changes.py", str(prev), "--out", str(out)])
    rc.main()
    return out.read_text(encoding="utf-8"), capsys.readouterr().err


def added(md):
    return md.split("### Added", 1)[1].split("\n### ", 1)[0]


def line_of(md, title):
    return next(l for l in added(md).splitlines() if l.startswith(f"- **{title}**"))


AUTO = {"from": "series", "why": 'RTP tags it "Séries Estrangeiras"; AI says foreign: Norwegian series'}


def test_an_added_row_with_an_auto_field_says_it_was_placed_automatically_with_both_sections_and_the_reason(env, monkeypatch, capsys):
    md, _ = report(env, monkeypatch, capsys, [row("Porni", 500, s="foreign", auto=AUTO)])
    l = line_of(md, "Porni")
    assert "**placed automatically**" in l
    assert "Foreign-language fiction" in l
    assert "would be Portuguese TV series" in l
    assert AUTO["why"] in l
    assert "Please confirm." in l


def test_the_auto_line_names_the_section_it_would_have_been_in_for_documentaries(env, monkeypatch, capsys):
    md, _ = report(env, monkeypatch, capsys, [row("Doc", 501, s="intl", auto={"from": "docs", "why": "AI says foreign: x"})])
    l = line_of(md, "Doc")
    assert "International documentaries" in l and "would be Documentaries (Portugal)" in l


def test_the_auto_line_still_matches_what_mark_reviewed_reads(env, monkeypatch, capsys):
    md, _ = report(env, monkeypatch, capsys, [row("Porni", 500, s="foreign", auto=AUTO), row("Plain", 501)])
    assert sorted(re.findall(r"pid `(\d+)`", added(md))) == ["500", "501"]
    l = line_of(md, "Porni")
    assert l.startswith("- **Porni** (Foreign-language fiction, pid `500`): " + url(500))


def test_a_row_without_an_auto_field_has_no_placed_automatically_text(env, monkeypatch, capsys):
    md, _ = report(env, monkeypatch, capsys, [row("Plain", 501), row("Porni", 500, s="foreign", auto=AUTO)])
    l = line_of(md, "Plain")
    assert "placed automatically" not in l and "would be" not in l


def test_the_added_heading_and_summary_line_are_unchanged_by_auto_rows(env, monkeypatch, capsys):
    md, err = report(env, monkeypatch, capsys, [row("Porni", 500, s="foreign", auto=AUTO), row("Plain", 501)])
    assert "### Added (2): please check for foreign-language titles" in md
    assert "2 added, 0 removed" in err


def test_the_intro_no_longer_says_suggestions_are_never_applied(env, monkeypatch, capsys):
    md, _ = report(env, monkeypatch, capsys, [row("Plain", 501)])
    assert "never applied automatically" not in md


def test_the_intro_explains_how_to_confirm_or_reverse_a_placement(env, monkeypatch, capsys):
    md, _ = report(env, monkeypatch, capsys, [row("Porni", 500, s="foreign", auto=AUTO)])
    intro = added(md).split("- **", 1)[0]
    for word in ("foreign_fiction", "international_documentary", "confirmed_portuguese",
                 "placed automatically", "Séries Estrangeiras", "mark_reviewed.py"):
        assert word in intro, word


@pytest.mark.parametrize("n_auto,n_plain", [(0, 1), (1, 1), (2, 1)])
def test_the_intro_states_how_many_added_titles_were_placed_automatically(env, monkeypatch, capsys, n_auto, n_plain):
    extra = [row(f"Auto {i}", 500 + i, s="foreign", auto=AUTO) for i in range(n_auto)] + \
            [row(f"Plain {i}", 600 + i) for i in range(n_plain)]
    md, _ = report(env, monkeypatch, capsys, extra)
    intro = added(md).split("- **", 1)[0]
    total = n_auto + n_plain
    assert f"{n_auto} of the {total}" in intro


def test_a_grace_row_with_an_auto_field_is_not_counted_as_added(env, monkeypatch, capsys):
    md, _ = report(env, monkeypatch, capsys, [row("Plain", 501), row("Kept", 502, s="foreign", auto=AUTO, grace="2026-12-01")])
    assert "### Added (1)" in md
    assert "Kept" not in added(md)
