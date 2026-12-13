"""Step 5: load_overrides, and main() reading and writing its files."""
import json
import sys

import pytest

import common
import step05_dataset as s5


# --- load_overrides ---------------------------------------------------------------

def test_load_overrides_turns_lists_into_sets_and_leaves_other_values(tmp_path):
    f = tmp_path / "ov.json"
    f.write_text(json.dumps({
        "foreign_fiction": ["1", "2", "2"],
        "notes": {"1": "nota"},
        "exclude_title_pattern": "abc",
        "min_subtitle_lines": 30,
    }), encoding="utf-8")
    ov = s5.load_overrides(f)
    assert ov["foreign_fiction"] == {"1", "2"}
    assert isinstance(ov["foreign_fiction"], set)
    assert ov["notes"] == {"1": "nota"}
    assert ov["exclude_title_pattern"] == "abc"
    assert ov["min_subtitle_lines"] == 30


def test_load_overrides_with_no_argument_reads_the_real_config():
    ov = s5.load_overrides()
    for key in ("foreign_fiction", "international_documentary", "language_and_literature",
                "notes", "rename", "exclude_title_pattern", "min_subtitle_lines"):
        assert key in ov
    assert isinstance(ov["foreign_fiction"], set)
    assert isinstance(ov["notes"], dict)


# --- main() -----------------------------------------------------------------------

def made_up_inputs():
    catalogue = {
        "1": {"title": "Série A", "cats": ["ficcao"], "url": "/play/p1/e1/a",
              "meta": "Ep 05 set. 2026"},
        "2": {"title": "Série A", "cats": ["ficcao"], "url": "/play/p2/e1/a",
              "meta": "Ep 01 jan. 2025"},
        "3": {"title": "Documentário B", "cats": ["historia"], "url": "/play/p3/e1/b",
              "meta": "Ep 10 mar. 2024"},
    }
    def sub(title, eps):
        return {"has_subs": True, "vtt_stats": [100], "program_title": title, "episodes": eps,
                "keywords": "RTP1|Geral", "collections": [], "desc": "Descrição",
                "file_key": "/nas2.share/x"}
    subs = {"1": sub("Série A", 10), "2": sub("Série A", 8), "3": sub("Documentário B", 4)}
    return catalogue, subs


@pytest.fixture
def data(tmp_path, monkeypatch):
    monkeypatch.setattr(common, "DATA", tmp_path)
    catalogue, subs = made_up_inputs()
    (tmp_path / "catalogue.json").write_text(json.dumps(catalogue), encoding="utf-8")
    (tmp_path / "subtitles.json").write_text(json.dumps(subs), encoding="utf-8")
    return tmp_path, catalogue, subs


def test_main_writes_dataset_and_draft_matching_build_rows(data, monkeypatch):
    path, catalogue, subs = data
    monkeypatch.setattr(sys, "argv", ["step05_dataset.py"])
    s5.main()
    rows, pid_section = s5.build_rows(catalogue, subs, {}, {}, s5.load_overrides())
    assert rows, "the made-up inputs should give at least one row"
    assert json.loads((path / "dataset.json").read_text(encoding="utf-8")) == rows
    assert json.loads((path / "dataset_draft.json").read_text(encoding="utf-8")) == \
        {"pid_section": pid_section}


def test_main_draft_only_writes_the_draft_and_no_dataset(data, monkeypatch):
    path, catalogue, subs = data
    monkeypatch.setattr(sys, "argv", ["step05_dataset.py", "--draft-only"])
    s5.main()
    _, pid_section = s5.build_rows(catalogue, subs, {}, {}, s5.load_overrides())
    assert pid_section
    assert json.loads((path / "dataset_draft.json").read_text(encoding="utf-8")) == \
        {"pid_section": pid_section}
    assert not (path / "dataset.json").exists()


def test_main_reads_rights_and_synopses_when_present(data, monkeypatch):
    path, catalogue, subs = data
    (path / "rights.json").write_text(json.dumps({"1": {"rights": 1}}), encoding="utf-8")
    (path / "synopses.json").write_text(json.dumps({"1": "Sinopse do show"}), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["step05_dataset.py"])
    s5.main()
    rows, _ = s5.build_rows(catalogue, subs, {"1": {"rights": 1}}, {"1": "Sinopse do show"},
                            s5.load_overrides())
    assert json.loads((path / "dataset.json").read_text(encoding="utf-8")) == rows
    serie = next(r for r in rows if r["n"] == "Série A")
    assert serie["x"] == "Sinopse do show" and serie["ok"] == 1


def test_main_without_subtitles_file_stops(tmp_path, monkeypatch):
    monkeypatch.setattr(common, "DATA", tmp_path)
    (tmp_path / "catalogue.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["step05_dataset.py"])
    with pytest.raises(SystemExit):
        s5.main()
    assert not (tmp_path / "dataset.json").exists()


def test_main_with_empty_subtitles_file_stops(tmp_path, monkeypatch):
    monkeypatch.setattr(common, "DATA", tmp_path)
    (tmp_path / "subtitles.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["step05_dataset.py"])
    with pytest.raises(SystemExit):
        s5.main()
