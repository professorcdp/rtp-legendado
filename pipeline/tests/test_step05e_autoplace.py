"""Step 5e: a new title that looks foreign starts in the foreign section (#95, decision 0015).

The module is imported inside the `ap` fixture so that, until it exists, each test fails
on its own rather than the whole file failing at collection."""
import importlib
import json
import sys

import pytest

import common
import step05d_classify as s5d


@pytest.fixture
def ap():
    return importlib.import_module("step05e_autoplace")


def url(p, slug="titulo"):
    return f"https://www.rtp.pt/play/p{p}/e1/{slug}"


def row(p, s="series", more=(), x=None, dk="20260101", **extra):
    r = {"s": s, "n": f"Title {p}", "u": url(p), "x": x if x is not None else f"description {p}",
         "more": [{"u": u} for u in more], "dk": dk}
    r.update(extra)
    return r


def verdict(p, v, reason="Norwegian series", date="2026-12-28", desc=None, key=True):
    entry = {"pid": str(p), "n": f"Title {p}", "verdict": v, "reason": reason, "date": date}
    k = s5d.cache_key(str(p), desc if desc is not None else f"description {p}")
    return {k: entry}


def tag(p, *tags):
    return {str(p): {"collections": list(tags)}}


NO_OV = {}


def place(ap, rows, ov=NO_OV, reviewed=frozenset(), cache=None, subs=None):
    return ap.auto_place(rows, ov, set(reviewed) if reviewed is not None else None,
                         cache or {}, subs or {})


# --- 1. the verdict moves a row ---------------------------------------------------------

@pytest.mark.parametrize("old,new", [("series", "foreign"), ("film", "foreign"), ("docs", "intl")])
def test_an_unreviewed_row_with_a_foreign_verdict_moves_to_the_matching_foreign_section(ap, old, new):
    r = row(1, s=old)
    moved = place(ap, [r], cache=verdict(1, "foreign"))
    assert r["s"] == new
    assert moved == [r]


def test_constants_are_as_specified(ap):
    assert ap.FOREIGN_TAG == "Séries Estrangeiras"
    assert ap.TARGET == {"series": "foreign", "film": "foreign", "docs": "intl"}


# --- 2. the tag moves a row ---------------------------------------------------------------

@pytest.mark.parametrize("v", [None, "unsure", "portuguese"])
def test_the_foreign_series_tag_moves_a_row_whatever_the_verdict(ap, v):
    r = row(1)
    cache = verdict(1, v) if v else {}
    place(ap, [r], cache=cache, subs=tag(1, "Séries Estrangeiras"))
    assert r["s"] == "foreign"


@pytest.mark.parametrize("t", ["séries estrangeiras", "SÉRIES ESTRANGEIRAS", "  Séries Estrangeiras  "])
def test_the_tag_is_matched_ignoring_letter_case_and_end_spaces(ap, t):
    r = row(1)
    place(ap, [r], subs=tag(1, t))
    assert r["s"] == "foreign"


def test_the_tag_on_a_merged_season_moves_the_row(ap):
    r = row(1, more=[url(2)])
    place(ap, [r], subs={"1": {"collections": []}, "2": {"collections": ["Séries Estrangeiras"]}})
    assert r["s"] == "foreign"


def test_the_tag_moves_a_docs_row_to_international_documentaries(ap):
    r = row(1, s="docs")
    place(ap, [r], subs=tag(1, "Séries Estrangeiras"))
    assert r["s"] == "intl"


# --- 3 and 4. things that do not move a row --------------------------------------------------

def test_cinema_internacional_alone_does_not_move_a_row(ap):
    r = row(1, s="film")
    moved = place(ap, [r], subs=tag(1, "Cinema Internacional"))
    assert r["s"] == "film" and moved == [] and "auto" not in r


@pytest.mark.parametrize("v", ["unsure", "portuguese"])
def test_an_unsure_or_portuguese_verdict_without_the_tag_moves_nothing(ap, v):
    r = row(1)
    moved = place(ap, [r], cache=verdict(1, v), subs=tag(1, "Séries nacionais"))
    assert r["s"] == "series" and moved == [] and "auto" not in r


def test_a_row_with_no_verdict_and_no_tag_moves_nothing(ap):
    r = row(1)
    assert place(ap, [r]) == [] and r["s"] == "series"


def test_a_verdict_for_a_different_programme_does_not_move_this_row(ap):
    r = row(1)
    place(ap, [r], cache=verdict(2, "foreign"))
    assert r["s"] == "series"


# --- 5. reviewed -----------------------------------------------------------------------------

def test_a_reviewed_row_is_not_moved(ap):
    r = row(1)
    place(ap, [r], reviewed={"1"}, cache=verdict(1, "foreign"), subs=tag(1, "Séries Estrangeiras"))
    assert r["s"] == "series"


def test_a_row_is_not_moved_when_only_a_merged_season_is_reviewed(ap):
    r = row(1, more=[url(2)])
    place(ap, [r], reviewed={"2"}, cache=verdict(1, "foreign"))
    assert r["s"] == "series"


def test_an_unreviewed_row_moves_while_a_reviewed_one_beside_it_stays(ap):
    a, b = row(1), row(2)
    cache = {**verdict(1, "foreign"), **verdict(2, "foreign")}
    moved = place(ap, [a, b], reviewed={"2"}, cache=cache)
    assert (a["s"], b["s"]) == ("foreign", "series") and moved == [a]


def test_nothing_moves_when_there_is_no_reviewed_list(ap):
    rows = [row(1), row(2, s="docs")]
    moved = ap.auto_place(rows, NO_OV, None, {**verdict(1, "foreign"), **verdict(2, "foreign")},
                          {**tag(1, "Séries Estrangeiras")})
    assert moved == [] and [r["s"] for r in rows] == ["series", "docs"]


# --- 6. hand lists win -----------------------------------------------------------------------

@pytest.mark.parametrize("listname,container", [
    ("foreign_fiction", list), ("foreign_fiction", set),
    ("international_documentary", list), ("language_and_literature", list),
    ("language_and_literature", set),
    ("confirmed_portuguese", dict),
])
def test_a_row_in_any_hand_list_is_not_moved_even_with_verdict_and_tag(ap, listname, container):
    r = row(1)
    ov = {listname: container(["1"]) if container is not dict else {"1": "note"}}
    moved = place(ap, [r], ov=ov, cache=verdict(1, "foreign"), subs=tag(1, "Séries Estrangeiras"))
    assert r["s"] == "series" and moved == []


def test_a_hand_list_entry_for_a_merged_season_also_blocks_the_move(ap):
    r = row(1, more=[url(2)])
    place(ap, [r], ov={"confirmed_portuguese": {"2": "x"}}, cache=verdict(1, "foreign"))
    assert r["s"] == "series"


def test_a_missing_hand_list_key_counts_as_empty(ap):
    r = row(1)
    place(ap, [r], ov={"foreign_fiction": ["99"]}, cache=verdict(1, "foreign"))
    assert r["s"] == "foreign"


# --- 7. other sections never move ---------------------------------------------------------------

@pytest.mark.parametrize("s", ["kids", "nature", "mag", "fun", "lang", "stage", "food", "music", "foreign", "intl"])
def test_rows_in_other_sections_are_never_moved(ap, s):
    r = row(1, s=s)
    moved = place(ap, [r], cache=verdict(1, "foreign"), subs=tag(1, "Séries Estrangeiras"))
    assert r["s"] == s and moved == [] and "auto" not in r


# --- 8. the auto field -------------------------------------------------------------------------

def test_auto_field_for_the_tag_only(ap):
    r = row(1, s="film")
    place(ap, [r], subs=tag(1, "Séries Estrangeiras"))
    assert r["auto"] == {"from": "film", "why": 'RTP tags it "Séries Estrangeiras"'}


def test_auto_field_for_the_verdict_only(ap):
    r = row(1, s="docs")
    place(ap, [r], cache=verdict(1, "foreign", reason="Brazilian documentary"))
    assert r["auto"] == {"from": "docs", "why": "AI says foreign: Brazilian documentary"}


def test_auto_field_for_both_has_the_tag_first(ap):
    r = row(1)
    place(ap, [r], cache=verdict(1, "foreign", reason="Norwegian series"), subs=tag(1, "Séries Estrangeiras"))
    assert r["auto"] == {"from": "series",
                         "why": 'RTP tags it "Séries Estrangeiras"; AI says foreign: Norwegian series'}


def test_a_row_that_is_not_moved_gets_no_auto_field(ap):
    r = row(1)
    place(ap, [r])
    assert "auto" not in r


def test_a_leftover_auto_field_is_removed_from_a_row_that_no_longer_qualifies(ap):
    stale = row(1, s="foreign", auto={"from": "series", "why": "old"})
    ok = row(2, s="series", auto={"from": "series", "why": "old"})
    place(ap, [stale, ok])
    assert "auto" not in stale and "auto" not in ok
    assert stale["s"] == "foreign"      # a row already in the foreign section is left where it is


def test_a_leftover_auto_field_is_replaced_by_todays_reason(ap):
    r = row(1, auto={"from": "series", "why": "old reason"})
    place(ap, [r], cache=verdict(1, "foreign", reason="new reason"))
    assert r["auto"] == {"from": "series", "why": "AI says foreign: new reason"}


# --- 9. verdict lookup ---------------------------------------------------------------------------

def test_the_exact_description_entry_is_used_when_present_even_if_a_newer_one_exists(ap):
    r = row(1, x="current text")
    cache = {**verdict(1, "foreign", reason="exact one", date="2026-01-01", desc="current text"),
             **verdict(1, "portuguese", reason="newer other", date="2026-12-01", desc="older text")}
    place(ap, [r], cache=cache)
    assert r["auto"]["why"] == "AI says foreign: exact one"


def test_the_exact_entry_saying_portuguese_beats_a_newer_foreign_entry(ap):
    r = row(1, x="current text")
    cache = {**verdict(1, "portuguese", date="2026-01-01", desc="current text"),
             **verdict(1, "foreign", date="2026-12-01", desc="older text")}
    place(ap, [r], cache=cache)
    assert r["s"] == "series"


def test_without_an_exact_entry_the_latest_dated_entry_for_the_pid_is_used(ap):
    r = row(1, x="changed text")
    cache = {**verdict(1, "portuguese", reason="old", date="2026-01-01", desc="v1"),
             **verdict(1, "foreign", reason="newest", date="2026-12-20", desc="v2"),
             **verdict(1, "unsure", reason="middle", date="2026-06-01", desc="v3")}
    place(ap, [r], cache=cache)
    assert r["auto"]["why"] == "AI says foreign: newest"


def test_without_an_exact_entry_a_newest_entry_that_is_not_foreign_means_no_move(ap):
    r = row(1, x="changed text")
    cache = {**verdict(1, "foreign", date="2026-01-01", desc="v1"),
             **verdict(1, "portuguese", date="2026-12-20", desc="v2")}
    place(ap, [r], cache=cache)
    assert r["s"] == "series"


def test_the_verdict_is_looked_up_by_the_main_link_pid_not_a_merged_season(ap):
    r = row(1, more=[url(2)])
    place(ap, [r], cache=verdict(2, "foreign"))
    assert r["s"] == "series"


# --- 10. grace period ----------------------------------------------------------------------------

def test_a_row_in_its_grace_period_is_moved_by_the_same_rule(ap):
    r = row(1, grace="2026-12-01")
    place(ap, [r], cache=verdict(1, "foreign"))
    assert r["s"] == "foreign" and r["grace"] == "2026-12-01" and r["auto"]["from"] == "series"


# --- 11. main() ----------------------------------------------------------------------------------

@pytest.fixture
def env(tmp_path, monkeypatch, ap):
    monkeypatch.setattr(common, "DATA", tmp_path)
    cfg = tmp_path / "overrides.json"
    cfg.write_text(json.dumps({"foreign_fiction": ["50"], "confirmed_portuguese": {"60": "x"}}), encoding="utf-8")
    monkeypatch.setattr(ap, "CONFIG", cfg)
    return tmp_path


def write(env, name, data):
    (env / name).write_text(json.dumps(data), encoding="utf-8")


def read(env, name):
    return json.loads((env / name).read_text(encoding="utf-8"))


def run_main(ap, monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["step05e_autoplace.py", *args])
    ap.main()


def sample_rows():
    return [
        row(1, s="series", dk="20260101"),                 # unreviewed, foreign verdict: moves
        row(2, s="docs", dk="20260301"),                   # unreviewed, tag: moves to intl
        row(3, s="series", dk="20260201"),                 # reviewed: stays
        row(4, s="film", dk="20260401"),                   # no signal: stays
        row(50, s="series", dk="20260501"),                # hand list: stays
        row(60, s="film", dk="20260601"),                  # confirmed Portuguese: stays
        row(5, s="kids", dk="20260101"),
    ]


def main_files(env):
    write(env, "dataset.json", sample_rows())
    write(env, "reviewed.json", {"pids": ["3"], "log": []})
    write(env, "classify.json", {**verdict(1, "foreign"), **verdict(3, "foreign"), **verdict(4, "unsure"),
                                 **verdict(50, "foreign"), **verdict(60, "foreign"), **verdict(5, "foreign")})
    write(env, "subtitles.json", {**tag(2, "Séries Estrangeiras")})


def test_main_moves_the_right_rows_and_saves_them_sorted(env, ap, monkeypatch):
    main_files(env)
    run_main(ap, monkeypatch)
    out = read(env, "dataset.json")
    by_n = {r["n"]: r for r in out}
    assert by_n["Title 1"]["s"] == "foreign" and by_n["Title 2"]["s"] == "intl"
    for n, s in [("Title 3", "series"), ("Title 4", "film"), ("Title 50", "series"),
                 ("Title 60", "film"), ("Title 5", "kids")]:
        assert by_n[n]["s"] == s and "auto" not in by_n[n]
    keys = [(r["s"], -int(r["dk"] or 0)) for r in out]
    assert keys == sorted(keys)
    assert len(out) == 7


def test_main_logs_how_many_titles_were_placed_and_their_names(env, ap, monkeypatch, capsys):
    main_files(env)
    run_main(ap, monkeypatch)
    err = capsys.readouterr().err
    assert "2" in err and "Title 1" in err and "Title 2" in err and "Title 3" not in err


def test_main_stops_when_there_is_no_dataset(env, ap, monkeypatch):
    with pytest.raises(SystemExit) as e:
        run_main(ap, monkeypatch)
    assert "run steps 1-6 first" in str(e.value)


def test_main_stops_when_the_dataset_is_empty(env, ap, monkeypatch):
    write(env, "dataset.json", [])
    with pytest.raises(SystemExit) as e:
        run_main(ap, monkeypatch)
    assert "run steps 1-6 first" in str(e.value)


def test_main_moves_nothing_when_reviewed_json_is_missing(env, ap, monkeypatch):
    main_files(env)
    (env / "reviewed.json").unlink()
    run_main(ap, monkeypatch)
    assert [r["s"] for r in read(env, "dataset.json")] == [r["s"] for r in sorted(
        sample_rows(), key=lambda o: (o["s"], -int(o["dk"] or 0)))]
    assert all("auto" not in r for r in read(env, "dataset.json"))


def test_main_works_when_classify_and_subtitles_files_are_missing(env, ap, monkeypatch):
    write(env, "dataset.json", sample_rows())
    write(env, "reviewed.json", {"pids": [], "log": []})
    run_main(ap, monkeypatch)
    out = read(env, "dataset.json")
    assert {r["n"]: r["s"] for r in out}["Title 1"] == "series"


def test_main_dry_run_prints_the_rows_that_would_move_and_changes_no_file(env, ap, monkeypatch, capsys):
    main_files(env)
    before = (env / "dataset.json").read_bytes()
    run_main(ap, monkeypatch, "--dry-run")
    assert (env / "dataset.json").read_bytes() == before
    cap = capsys.readouterr()
    text = cap.out + cap.err
    assert "Title 1" in text and "Title 2" in text and "Title 3" not in text
    assert "series" in text and "foreign" in text and "docs" in text and "intl" in text
    assert "AI says foreign" in text and "Séries Estrangeiras" in text


def test_main_dry_run_writes_no_new_file(env, ap, monkeypatch):
    main_files(env)
    names = sorted(p.name for p in env.iterdir())
    run_main(ap, monkeypatch, "--dry-run")
    assert sorted(p.name for p in env.iterdir()) == names


def test_running_main_twice_gives_the_same_result(env, ap, monkeypatch):
    main_files(env)
    run_main(ap, monkeypatch)
    first = (env / "dataset.json").read_bytes()
    run_main(ap, monkeypatch)
    assert (env / "dataset.json").read_bytes() == first


# --- 12. run_all ---------------------------------------------------------------------------------

def test_run_all_runs_auto_place_after_classify_and_before_render():
    import run_all
    names = [n for n, _ in run_all.STEPS]
    assert "auto-place" in names
    i = names.index("auto-place")
    assert names[i - 1] == "classify" and names[i + 1] == "render"
    cmd = dict(run_all.STEPS)["auto-place"]
    assert cmd == [sys.executable, "step05e_autoplace.py"]
    assert "auto-place" not in run_all.API_STEPS


# --- 14. the module itself makes no network request -----------------------------------------------

def test_the_module_is_offline_and_needs_no_key(ap, monkeypatch):
    import socket
    def boom(*a, **k):
        raise AssertionError("network used")
    monkeypatch.setattr(socket, "create_connection", boom)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    rows = [row(1)]
    ap.auto_place(rows, {}, set(), verdict(1, "foreign"), {})
    assert rows[0]["s"] == "foreign"
