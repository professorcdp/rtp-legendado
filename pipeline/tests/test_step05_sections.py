"""Step 5: which section build_rows puts a program in, and which programs it leaves out."""
import pytest

import step05_dataset as s5

OV = {
    "foreign_fiction": set(),
    "international_documentary": set(),
    "language_and_literature": set(),
    "notes": {},
    "page_notes": {},
    "rename": {},
    "exclude_title_pattern": "Trailer|^Remo$",
    "min_subtitle_lines": 30,
}


def make_ov(**changes):
    ov = {k: (set(v) if isinstance(v, set) else dict(v) if isinstance(v, dict) else v)
          for k, v in OV.items()}
    ov.update(changes)
    return ov


def build(programs, ov=None, rights=None, synopses=None):
    """programs: {pid: dict(cat=..., sub=...)}. Returns (rows, pid_section)."""
    catalogue = {pid: p.get("cat", {}) for pid, p in programs.items()}
    subs = {pid: p["sub"] for pid, p in programs.items()}
    return s5.build_rows(catalogue, subs, rights or {}, synopses or {}, ov or make_ov())


def prog(title="Programa Um", cats=(), keywords="RTP1|Geral", collections=(), episodes=10,
         lines=120, **extra):
    sub = {"has_subs": True, "vtt_stats": [lines], "program_title": title,
           "episodes": episodes, "keywords": keywords, "collections": list(collections),
           "desc": "", "file_key": "/nas2.share/x"}
    sub.update(extra)
    return {"cat": {"title": title, "cats": list(cats), "url": "/play/p1/e1/x",
                    "meta": "x 05 set. 2026"}, "sub": sub}


def section_of(**kw):
    _, pid_section = build({"1": prog(**kw)})
    return pid_section["1"]["section"]


# --- the 13 section rules, each with one made-up program -----------------------

def test_rule1_pid_in_foreign_fiction_is_foreign():
    _, ps = build({"1": prog(cats=["ficcao"])}, make_ov(foreign_fiction={"1"}))
    assert ps["1"]["section"] == "foreign"


def test_rule2_pid_in_international_documentary_is_intl():
    _, ps = build({"1": prog()}, make_ov(international_documentary={"1"}))
    assert ps["1"]["section"] == "intl"


def test_rule3_pid_in_language_and_literature_is_lang():
    _, ps = build({"1": prog()}, make_ov(language_and_literature={"1"}))
    assert ps["1"]["section"] == "lang"


def test_rule4_children_category_is_kids():
    assert section_of(cats=["infantis-e-juvenis"]) == "kids"


def test_rule5_fiction_with_theatre_collection_is_stage():
    assert section_of(cats=["ficcao"], collections=["Teatro Português"]) == "stage"


def test_rule5_fiction_with_theatre_keyword_is_stage():
    assert section_of(cats=["ficcao"], keywords="RTP2|Teatro, Cultura") == "stage"


@pytest.mark.parametrize("collection", ["Cinema Português", "Filmes Portugueses", "Cinema Internacional"])
def test_rule6_fiction_in_a_cinema_collection_is_film_even_with_many_episodes(collection):
    assert section_of(cats=["ficcao"], collections=[collection], episodes=30) == "film"


def test_rule6_fiction_with_two_episodes_and_no_series_collection_is_film():
    assert section_of(cats=["ficcao"], episodes=2) == "film"


def test_rule6_fiction_with_two_episodes_but_a_series_collection_is_series():
    assert section_of(cats=["ficcao"], episodes=2, collections=["Séries nacionais"]) == "series"


def test_rule6_fiction_with_two_episodes_but_miniserie_in_title_is_series():
    assert section_of(cats=["ficcao"], episodes=2, title="A Minissérie") == "series"


def test_rule6_fiction_with_many_episodes_is_series():
    assert section_of(cats=["ficcao"], episodes=10) == "series"


def test_rule6_fiction_with_three_episodes_is_series():
    assert section_of(cats=["ficcao"], episodes=3) == "series"


def test_rule7_music_category_is_music():
    assert section_of(cats=["musica"]) == "music"


@pytest.mark.parametrize("kw", ["RTP2|Musicais, Cultura", "RTP2|Música, Cultura"])
def test_rule7_music_keyword_is_music(kw):
    assert section_of(keywords=kw) == "music"


def test_rule7_concert_collection_is_music():
    assert section_of(collections=["Concertos"]) == "music"


def test_rule8_theatre_collection_without_fiction_is_stage():
    assert section_of(cats=["artes"], collections=["Teatro"]) == "stage"


@pytest.mark.parametrize("cat", ["humor", "entretenimento"])
def test_rule9_humour_or_entertainment_is_fun(cat):
    assert section_of(cats=[cat]) == "fun"


def test_rule10_gastronomy_is_food():
    assert section_of(cats=["gastronomia"]) == "food"


def test_rule11_science_category_is_nature():
    assert section_of(cats=["ciencia-e-natureza"]) == "nature"


@pytest.mark.parametrize("col", ["Documentários de Ciência e Natureza", "Ecologia", "Ciência, Tecnologia"])
def test_rule11_science_collection_is_nature(col):
    assert section_of(collections=[col]) == "nature"


def test_rule11_biosfera_in_title_is_nature():
    assert section_of(title="Biosfera Viva") == "nature"


@pytest.mark.parametrize("cat", ["informacao", "entrevista-opiniao-e-debate", "institucionais", "saude"])
def test_rule12_information_style_categories_are_mag(cat):
    assert section_of(cats=[cat]) == "mag"


def test_rule12_outros_with_8_episodes_is_mag():
    assert section_of(cats=["outros"], episodes=8) == "mag"


def test_rule12_outros_with_7_episodes_is_docs():
    assert section_of(cats=["outros"], episodes=7) == "docs"


def test_rule13_anything_else_is_docs():
    assert section_of(cats=["historia"]) == "docs"


# --- order of the rules -------------------------------------------------------

def test_foreign_fiction_wins_over_children_category():
    _, ps = build({"1": prog(cats=["infantis-e-juvenis"])}, make_ov(foreign_fiction={"1"}))
    assert ps["1"]["section"] == "foreign"


def test_international_documentary_wins_over_fiction():
    _, ps = build({"1": prog(cats=["ficcao"])}, make_ov(international_documentary={"1"}))
    assert ps["1"]["section"] == "intl"


# --- programs left out --------------------------------------------------------

def left_out(**kw):
    rows, ps = build({"1": prog(**kw)})
    assert rows == [] and ps == {}


def test_program_without_subtitles_is_left_out():
    left_out(has_subs=False)


def test_program_with_has_subs_missing_is_left_out():
    p = prog()
    del p["sub"]["has_subs"]
    rows, ps = build({"1": p})
    assert rows == [] and ps == {}


def test_program_below_the_minimum_caption_lines_is_left_out():
    left_out(lines=29)


def test_program_exactly_at_the_minimum_caption_lines_is_kept():
    rows, ps = build({"1": prog(lines=30)})
    assert len(rows) == 1 and "1" in ps


def test_program_with_empty_title_is_left_out():
    p = prog(title="")
    p["cat"]["title"] = ""
    rows, ps = build({"1": p})
    assert rows == [] and ps == {}


def test_program_whose_title_matches_exclusion_in_other_letter_case_is_left_out():
    left_out(title="O TRAILER do filme")


def test_exclusion_pattern_is_not_applied_to_titles_that_do_not_match():
    rows, _ = build({"1": prog(title="Remo e os outros")})
    assert len(rows) == 1


def test_missing_program_title_falls_back_to_catalogue_title():
    p = prog(title="x")
    del p["sub"]["program_title"]
    p["cat"]["title"] = "Título do Catálogo"
    rows, ps = build({"1": p})
    assert rows[0]["n"] == "Título do Catálogo"
    assert ps["1"]["name"] == "Título do Catálogo"


def test_title_is_unescaped_twice_and_stripped():
    rows, _ = build({"1": prog(title="  Pão &amp;amp; Vinho ")})
    assert rows[0]["n"] == "Pão & Vinho"


def test_rename_replaces_the_name():
    rows, ps = build({"1": prog(title="Nome Velho")}, make_ov(rename={"1": "Nome Novo"}))
    assert rows[0]["n"] == "Nome Novo"
    assert ps["1"]["name"] == "Nome Novo"
