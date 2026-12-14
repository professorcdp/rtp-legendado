"""Step 7: main() reads the list, writes the page, the spreadsheet and CNAME, and stops without a list."""
import copy
import csv
import json
import sys
from datetime import date

import pytest

import common
import step07_render as s7


def snapshot_rows():
    return copy.deepcopy(common.load_snapshot("dataset-2026-09-11.json"))


@pytest.fixture
def env(tmp_path, monkeypatch):
    data = tmp_path / "data"
    data.mkdir()
    out = tmp_path / "out"
    monkeypatch.setattr(common, "DATA", data)
    return data, out


def put_rows(data, rows):
    (data / "dataset.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")


def run_main(monkeypatch, out, *extra, site="https://example.test", checked_on="11 Sep 2026"):
    argv = ["step07_render.py", "--out", str(out / "index.html"), "--csv", str(out / "list.csv"),
            "--site-url", site]
    if checked_on:
        argv += ["--checked-on", checked_on]
    monkeypatch.setattr(sys, "argv", argv + list(extra))
    s7.main()


# --- 13. a normal run -----------------------------------------------------------------

def test_main_writes_the_page_the_spreadsheet_and_cname_from_build_page_and_csv_table(env, monkeypatch):
    data, out = env
    rows = snapshot_rows()
    put_rows(data, rows)
    run_main(monkeypatch, out)
    expected = s7.build_page(rows, site_url="https://example.test", checked_on="11 Sep 2026",
                             checked_n=6268, today=date.today(), built=date(2026, 9, 11))
    assert (out / "index.html").read_text(encoding="utf-8") == expected
    with (out / "list.csv").open(newline="", encoding="utf-8") as f:
        got = list(csv.reader(f))
    assert got == [[str(c) for c in row] for row in s7.csv_table(rows)]
    assert len(got) == 650
    assert (out / "CNAME").read_text(encoding="utf-8") == "example.test\n"
    assert not (data / "build_info.json").exists()


# --- 14. other options ----------------------------------------------------------------

def test_a_github_io_address_writes_no_cname(env, monkeypatch):
    data, out = env
    put_rows(data, snapshot_rows())
    run_main(monkeypatch, out, site="https://someone.github.io/x")
    assert (out / "index.html").exists()
    assert not (out / "CNAME").exists()


def test_with_subtitles_main_saves_build_info_and_the_page_shows_the_count(env, monkeypatch):
    data, out = env
    put_rows(data, snapshot_rows())
    (data / "subtitles.json").write_text(json.dumps({"1": {}, "2": {}, "3": {}}), encoding="utf-8")
    run_main(monkeypatch, out)
    info = json.loads((data / "build_info.json").read_text(encoding="utf-8"))
    assert info == {"checked_on": "11 Sep 2026", "checked_n": 3}
    page = (out / "index.html").read_text(encoding="utf-8")
    assert "<b>3</b><span>TV programs checked</span>" in page


def test_without_subtitles_main_uses_the_saved_build_info(env, monkeypatch):
    data, out = env
    put_rows(data, snapshot_rows())
    (data / "build_info.json").write_text(json.dumps({"checked_on": "02 Nov 2026", "checked_n": 7000}),
                                          encoding="utf-8")
    run_main(monkeypatch, out, checked_on=None)
    page = (out / "index.html").read_text(encoding="utf-8")
    assert "<b>7,000</b><span>TV programs checked</span>" in page
    assert "captions checked 02 Nov 2026" in page


def test_build_date_decides_which_rows_are_new(env, monkeypatch):
    data, out = env
    rows = snapshot_rows()
    rows[0]["fs"] = "2026-09-15"
    put_rows(data, rows)
    run_main(monkeypatch, out, "--build-date", "2026-09-20")
    page = (out / "index.html").read_text(encoding="utf-8")
    assert page.count('data-new="1"') == 1
    assert 'data-sec="new">New this week<b>1</b>' in page


def test_without_build_date_new_counts_back_from_the_checked_on_date(env, monkeypatch):
    data, out = env
    rows = snapshot_rows()
    rows[0]["fs"] = "2026-09-01"          # 10 days before 11 Sep: not new; 4 days before 5 Sep: new
    put_rows(data, rows)
    run_main(monkeypatch, out)
    assert 'data-new="1"' not in (out / "index.html").read_text(encoding="utf-8")
    run_main(monkeypatch, out, "--build-date", "2026-09-05")
    assert (out / "index.html").read_text(encoding="utf-8").count('data-new="1"') == 1


# --- 15. no list ----------------------------------------------------------------------

def test_main_with_no_dataset_stops_and_writes_nothing(env, monkeypatch):
    data, out = env
    with pytest.raises(SystemExit):
        run_main(monkeypatch, out)
    assert not out.exists() or list(out.iterdir()) == []
