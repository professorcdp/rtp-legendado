"""Step 5: merging seasons into rows and the fields of each row."""
import step05_dataset as s5

OV = {
    "foreign_fiction": set(),
    "international_documentary": set(),
    "language_and_literature": set(),
    "notes": {},
    "page_notes": {},
    "rename": {},
    "exclude_title_pattern": "Trailer",
    "min_subtitle_lines": 30,
}


def make_ov(**changes):
    ov = {k: (set(v) if isinstance(v, set) else dict(v) if isinstance(v, dict) else v)
          for k, v in OV.items()}
    ov.update(changes)
    return ov


def prog(title="Série Um", cats=("historia",), date="05 set. 2026", episodes=10,
         file_key="/nas2.share/x", url="default", keywords="RTP1|Ficção, x",
         collections=(), desc="", pid="1"):
    meta = "Episódio " + date if date else "sem data"
    cat = {"title": title, "cats": list(cats), "meta": meta}
    if url == "default":
        cat["url"] = f"/play/p{pid}/e1/nome"
    elif url is not None:
        cat["url"] = url
    sub = {"has_subs": True, "vtt_stats": [100], "program_title": title, "episodes": episodes,
           "keywords": keywords, "collections": list(collections), "desc": desc,
           "file_key": file_key}
    return {"cat": cat, "sub": sub}


def build(programs, ov=None, rights=None, synopses=None):
    catalogue = {pid: p["cat"] for pid, p in programs.items()}
    subs = {pid: p["sub"] for pid, p in programs.items()}
    return s5.build_rows(catalogue, subs, rights or {}, synopses or {}, ov or make_ov())


def p(pid, **kw):
    return {pid: prog(pid=pid, **kw)}


def merged(*ps):
    out = {}
    for x in ps:
        out.update(x)
    return out


# --- the call itself ------------------------------------------------------------

def test_build_rows_returns_rows_and_pid_section_and_touches_no_files(tmp_path, monkeypatch):
    import common
    monkeypatch.setattr(common, "DATA", tmp_path)
    result = build(p("1"))
    assert isinstance(result, tuple) and len(result) == 2
    rows, pid_section = result
    assert isinstance(rows, list) and isinstance(pid_section, dict)
    assert list(tmp_path.iterdir()) == []


# --- merging ----------------------------------------------------------------------

def test_titles_differing_only_in_case_and_spacing_become_one_row():
    rows, _ = build(merged(
        p("1", title="Água de Mar", date="05 set. 2026", episodes=6),
        p("2", title="ÁGUA   de  mar", date="01 jan. 2025", episodes=12)))
    assert len(rows) == 1
    row = rows[0]
    assert row["n"] == "Água de Mar"          # the first program met
    assert row["e"] == 12                     # the larger episode count
    assert len(row["more"]) == 1
    assert row["more"][0]["u"] == "https://www.rtp.pt/play/p2/e1/nome"


def test_a_film_and_a_series_with_the_same_title_stay_two_rows():
    rows, _ = build(merged(
        p("1", title="Rosa", cats=("ficcao",), episodes=1),
        p("2", title="Rosa", cats=("ficcao",), episodes=12)))
    assert sorted(r["s"] for r in rows) == ["film", "series"]
    assert all(r["more"] == [] for r in rows)


def test_two_films_with_the_same_title_are_merged():
    rows, _ = build(merged(
        p("1", title="Rosa", cats=("ficcao",), episodes=1),
        p("2", title="Rosa", cats=("ficcao",), episodes=1, date="01 jan. 2020")))
    assert len(rows) == 1 and rows[0]["s"] == "film"


def test_merged_docs_and_series_give_a_series_row_whichever_comes_first():
    for order in (("1", "2"), ("2", "1")):
        progs = {
            "1": prog(pid="1", title="Mistura", cats=("historia",)),
            "2": prog(pid="2", title="Mistura", cats=("ficcao",), episodes=10),
        }
        rows, ps = build({k: progs[k] for k in order})
        assert len(rows) == 1
        assert rows[0]["s"] == "series"
        assert {ps["1"]["section"], ps["2"]["section"]} == {"docs", "series"}


# --- main season ------------------------------------------------------------------

def test_newest_season_is_the_main_link():
    rows, _ = build(merged(
        p("1", title="T", date="01 jan. 2024"),
        p("2", title="T", date="05 set. 2026"),
        p("3", title="T", date="10 mar. 2025")))
    row = rows[0]
    assert row["u"] == "https://www.rtp.pt/play/p2/e1/nome"
    assert row["d"] == "05 set. 2026"
    assert [m["u"] for m in row["more"]] == ["https://www.rtp.pt/play/p3/e1/nome",
                                              "https://www.rtp.pt/play/p1/e1/nome"]


def test_newest_season_portugal_only_gives_way_to_an_older_season_that_is_not():
    rows, _ = build(merged(
        p("1", title="T", date="01 jan. 2024", file_key="/nas2.share/x"),
        p("2", title="T", date="05 set. 2026", file_key="/nas2.share/pt/y")))
    row = rows[0]
    assert row["u"] == "https://www.rtp.pt/play/p1/e1/nome"
    assert row["d"] == "01 jan. 2024"
    assert row["more"] == [{"u": "https://www.rtp.pt/play/p2/e1/nome", "d": "05 set. 2026",
                            "r": None, "pt": 1}]
    assert row["pt"] == 0


def test_newest_season_stays_main_when_all_seasons_are_portugal_only():
    rows, _ = build(merged(
        p("1", title="T", date="01 jan. 2024", file_key="/a/pt/x"),
        p("2", title="T", date="05 set. 2026", file_key="/a/pt/y")))
    assert rows[0]["u"] == "https://www.rtp.pt/play/p2/e1/nome"


# --- Portugal-only ----------------------------------------------------------------

def test_pt_is_1_when_every_season_is_portugal_only():
    rows, _ = build(merged(p("1", title="T", file_key="/a/pt/x"),
                           p("2", title="T", file_key="/b/pt/y", date="01 jan. 2024")))
    assert rows[0]["pt"] == 1
    assert rows[0]["more"][0]["pt"] == 1


def test_pt_is_0_when_one_season_is_not_portugal_only():
    rows, _ = build(merged(p("1", title="T", file_key="/a/pt/x"),
                           p("2", title="T", file_key="/b/world/y", date="01 jan. 2024")))
    assert rows[0]["pt"] == 0


def test_single_program_not_portugal_only_has_pt_0_and_missing_file_key_is_not_pt():
    pr = p("1")
    pr["1"]["sub"]["file_key"] = None
    rows, _ = build(pr)
    assert rows[0]["pt"] == 0


# --- row fields -------------------------------------------------------------------

def test_link_uses_catalogue_url_or_the_play_page_fallback():
    rows, _ = build(p("7", url="/play/p7/e9/abc"))
    assert rows[0]["u"] == "https://www.rtp.pt/play/p7/e9/abc"
    rows, _ = build(p("7", url=None))
    assert rows[0]["u"] == "https://www.rtp.pt/play/p7/"


def test_date_text_and_sortable_date_with_a_date():
    rows, _ = build(p("1", date="05 set. 2026"))
    assert rows[0]["d"] == "05 set. 2026"
    assert rows[0]["dk"] == "20260905"


def test_date_fields_without_a_date():
    rows, _ = build(p("1", date=None))
    assert rows[0]["d"] == ""
    assert rows[0]["dk"] == "00000000"


def test_channel_comes_from_the_keywords_of_the_main_season():
    rows, _ = build(p("1", keywords="RTP1|Ficção, Drama"))
    assert rows[0]["c"] == "RTP1"
    rows, _ = build(merged(p("1", title="T", keywords="RTP2|Cultura", date="01 jan. 2020"),
                           p("2", title="T", keywords="RTP1|Ficção", date="05 set. 2026")))
    assert rows[0]["c"] == "RTP1"


def test_description_from_synopsis_is_marked_show_level():
    rows, _ = build(p("1", desc="descrição curta"), synopses={"1": "A sinopse   do\nprograma"})
    assert rows[0]["x"] == "A sinopse do programa"
    assert rows[0]["xs"] == 1


def test_description_from_desc_is_cut_to_160_characters_unescaped_and_collapsed():
    long = "&amp;" + ("ab  cd\n" * 60)
    rows, _ = build(p("1", desc=long))
    import re
    expected = re.sub(r"\s+", " ", ("&" + ("ab  cd\n" * 60))[:160])
    assert rows[0]["x"] == expected
    assert rows[0]["xs"] == 0
    assert "  " not in rows[0]["x"] and "\n" not in rows[0]["x"]
    assert len(rows[0]["x"]) <= 160


def test_short_desc_is_kept_whole():
    rows, _ = build(p("1", desc="Curta"))
    assert rows[0]["x"] == "Curta"


def test_note_and_tag_are_the_first_non_empty_among_the_seasons():
    ov = make_ov(notes={"2": "nota B", "3": "nota C"}, page_notes={"3": "etiqueta C"})
    rows, _ = build(merged(p("1", title="T", date="05 set. 2026"),
                           p("2", title="T", date="01 jan. 2025"),
                           p("3", title="T", date="01 jan. 2024")), ov)
    assert rows[0]["note"] == "nota B"
    assert rows[0]["tag"] == "etiqueta C"


def test_note_and_tag_are_empty_strings_when_none():
    rows, _ = build(p("1"))
    assert rows[0]["note"] == "" and rows[0]["tag"] == ""


def test_page_notes_may_be_absent_from_overrides():
    ov = make_ov()
    del ov["page_notes"]
    rows, _ = build(p("1"), ov)
    assert rows[0]["tag"] == ""


def test_rights_of_main_season_and_ok_when_only_an_older_season_has_rights():
    rows, _ = build(merged(p("1", title="T", date="01 jan. 2024"),
                           p("2", title="T", date="05 set. 2026")),
                    rights={"1": {"rights": 1}, "2": {"rights": 0}})
    row = rows[0]
    assert row["r"] == 0
    assert row["ok"] == 1
    assert row["more"][0]["r"] == 1


def test_rights_missing_gives_none_and_ok_0():
    rows, _ = build(p("1"))
    assert rows[0]["r"] is None
    assert rows[0]["ok"] == 0


def test_all_row_fields_are_present():
    rows, _ = build(p("1"))
    assert set(rows[0]) == {"s", "n", "u", "d", "dk", "e", "c", "x", "xs", "note", "tag",
                            "r", "ok", "pt", "more"}


# --- order and pid_section ---------------------------------------------------------

def test_rows_are_sorted_by_section_then_newest_first():
    rows, _ = build(merged(
        p("1", title="Docs Velho", cats=("historia",), date="01 jan. 2020"),
        p("2", title="Docs Novo", cats=("historia",), date="05 set. 2026"),
        p("3", title="Criança", cats=("infantis-e-juvenis",), date="01 jan. 2022"),
        p("4", title="Docs Meio", cats=("historia",), date="10 mar. 2023")))
    assert [(r["s"], r["n"]) for r in rows] == [
        ("docs", "Docs Novo"), ("docs", "Docs Meio"), ("docs", "Docs Velho"), ("kids", "Criança")]


def test_pid_section_has_one_entry_per_kept_program_before_merging():
    programs = merged(
        p("1", title="Mistura", cats=("historia",), episodes=3),
        p("2", title="Mistura", cats=("ficcao",), episodes=10),
        p("3", title="Fora", cats=("historia",)))
    programs["3"]["sub"]["has_subs"] = False
    rows, ps = build(programs)
    assert len(rows) == 1
    assert ps == {"1": {"section": "docs", "episodes": 3, "name": "Mistura"},
                  "2": {"section": "series", "episodes": 10, "name": "Mistura"}}
