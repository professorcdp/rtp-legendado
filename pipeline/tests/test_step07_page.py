"""Step 7: build_page() turns the list into the web page, with no files read from data/ and none written."""
import copy
import re
import shutil
from datetime import date

import pytest

import common
import step07_render as s7

SNAPSHOT_NAME = "dataset-2026-09-11.json"
SEPT_11 = date(2026, 9, 11)
SECTION_COUNTS = {"series": 72, "film": 55, "fun": 34, "lang": 7, "stage": 2, "docs": 227,
                  "nature": 64, "mag": 36, "food": 3, "kids": 48, "music": 29, "intl": 40,
                  "foreign": 32}


def snapshot_rows():
    return copy.deepcopy(common.load_snapshot(SNAPSHOT_NAME))


def page_of(rows, **over):
    args = dict(site_url="https://example.test", checked_on="11 Sep 2026", checked_n=6268,
                today=SEPT_11, built=SEPT_11)
    args.update(over)
    return s7.build_page(rows, **args)


@pytest.fixture(scope="module")
def snap_page():
    return page_of(snapshot_rows())


def sections_in(page):
    return re.findall(r'<section id="([^"]*)" data-key="([^"]*)" data-total="(\d+)"', page)


# --- 1. the page is whole -------------------------------------------------------------

def test_snapshot_page_is_a_html_string_with_649_rows(snap_page):
    assert isinstance(snap_page, str)
    assert snap_page.startswith("<!DOCTYPE html>")
    assert snap_page.count('<article class="row"') == 649


# --- 2. sections and chips ------------------------------------------------------------

def test_snapshot_page_has_13_sections_in_order_with_the_right_counts(snap_page):
    found = sections_in(snap_page)
    assert [k for _, k, _ in found] == [s[0] for s in s7.SECTIONS]
    assert len(found) == 13
    for anchor, key, total in found:
        assert int(total) == SECTION_COUNTS[key], key


def test_all_chip_and_each_section_chip_show_their_counts(snap_page):
    assert '<a class="chip active" href="#all" data-sec="">All<b>649</b></a>' in snap_page
    for key, anchor, title, _ in s7.SECTIONS:
        chip = (f'<a class="chip" href="#{anchor}" data-sec="{anchor}" data-key="{key}">'
                f'{s7.esc(title)}<b>{SECTION_COUNTS[key]}</b></a>')
        assert chip in snap_page, key


# --- 3. no unfilled slot --------------------------------------------------------------

def test_snapshot_page_has_no_unfilled_template_slot(snap_page):
    assert re.findall(r"\{\{[A-Z_]+\}\}", snap_page) == []
    assert "{{FONT:" not in snap_page


def test_an_extra_slot_in_the_template_stops_the_build_and_is_named(tmp_path, monkeypatch):
    shutil.copytree(common.ROOT / "templates", tmp_path / "templates")
    body = tmp_path / "templates" / "page_body.html"
    body.write_text(body.read_text(encoding="utf-8") + "\n<p>{{BOGUS_SLOT}}</p>\n", encoding="utf-8")
    monkeypatch.setattr(s7, "ROOT", tmp_path)
    with pytest.raises(SystemExit) as e:
        page_of(snapshot_rows())
    assert "BOGUS_SLOT" in str(e.value)


# --- 4. stats -------------------------------------------------------------------------

def test_snapshot_stats_band(snap_page):
    assert '<div class="stat"><b>6,268</b><span>TV programs checked</span></div>' in snap_page
    assert ('<b>649</b><span>programs listed</span>'
            '<small>649 with captions this week · 0 recently captioned</small>') in snap_page
    assert "<b>0</b><span>Portugal-only license</span>" in snap_page
    assert "<b>210</b><span>updated in the last year</span>" in snap_page


def test_updated_in_the_last_year_is_zero_when_today_is_far_later():
    page = page_of(snapshot_rows(), today=date(2030, 1, 1))
    assert "<b>0</b><span>updated in the last year</span>" in page
    assert "<b>210</b><span>updated in the last year</span>" not in page


# --- 5. Portugal-only -----------------------------------------------------------------

def test_five_portugal_only_rows_are_blocked_counted_and_flagged():
    rows = snapshot_rows()
    for r in rows[:5]:
        r["pt"] = 1
    page = page_of(rows)
    assert page.count('data-blocked="1"') == 5
    assert page.count('data-blocked="0"') == 644
    assert "<b>5</b><span>Portugal-only license</span>" in page
    assert page.count('<span class="flag">Portugal-only license</span>') == 5


def test_unchanged_snapshot_has_no_portugal_only_rows(snap_page):
    assert snap_page.count('data-blocked="1"') == 0
    assert snap_page.count('<span class="flag">Portugal-only license</span>') == 0


def test_setting_pt_on_copies_does_not_change_the_loaded_snapshot():
    rows = snapshot_rows()
    for r in rows[:5]:
        r["pt"] = 1
    page_of(rows)
    assert not any(r.get("pt") for r in common.load_snapshot(SNAPSHOT_NAME))


# --- 6. site address ------------------------------------------------------------------

def test_canonical_link_uses_the_site_address(snap_page):
    assert '<link rel="canonical" href="https://example.test/">' in snap_page


def test_a_trailing_slash_on_the_site_address_gives_the_same_page(snap_page):
    assert page_of(snapshot_rows(), site_url="https://example.test/") == snap_page


def test_social_description_gives_the_row_count(snap_page):
    m = re.search(r'<meta property="og:description" content="([^"]*)"', snap_page)
    assert m and "649 programs" in m.group(1)


# --- 7. no outside requests -----------------------------------------------------------

@pytest.mark.parametrize("needle", ["<script src=", 'rel="stylesheet"', "@import", "url(http", "<img"])
def test_snapshot_page_makes_no_outside_requests(snap_page, needle):
    assert needle not in snap_page


# --- 8. unknown or empty sections -----------------------------------------------------

def test_a_row_in_an_unknown_section_stops_the_build_and_names_the_row():
    rows = snapshot_rows()
    bad = copy.deepcopy(rows[0])
    bad["s"] = "nonsense"
    bad["n"] = "Título Desconhecido XYZ"
    rows.append(bad)
    with pytest.raises(SystemExit) as e:
        page_of(rows)
    assert "Título Desconhecido XYZ" in str(e.value)


def test_with_no_food_rows_the_page_has_12_sections_and_no_food_section():
    rows = [r for r in snapshot_rows() if r["s"] != "food"]
    page = page_of(rows)
    assert len(sections_in(page)) == 12
    assert 'data-key="food"' not in page


# --- 9. new this week -----------------------------------------------------------------

def test_snapshot_page_has_no_new_chip_and_no_new_rows(snap_page):
    assert 'data-sec="new"' not in snap_page
    assert 'data-new="1"' not in snap_page


def test_two_rows_first_seen_this_week_show_up_as_new_and_an_older_one_does_not():
    rows = snapshot_rows()
    rows[0]["fs"] = "2026-09-08"
    rows[1]["fs"] = "2026-09-08"
    rows[2]["fs"] = "2026-09-04"
    page = page_of(rows, built=date(2026, 9, 11))
    assert '<a class="chip" href="#new" data-sec="new">New this week<b>2</b></a>' in page
    assert page.count('data-new="1"') == 2


# --- 10. repeatable, and touches nothing ----------------------------------------------

def test_two_calls_with_the_same_arguments_give_the_same_page():
    assert page_of(snapshot_rows()) == page_of(snapshot_rows())


def test_build_page_works_and_leaves_an_empty_data_folder_empty(tmp_path, monkeypatch):
    monkeypatch.setattr(common, "DATA", tmp_path)
    page = page_of(snapshot_rows())
    assert page.startswith("<!DOCTYPE html>")
    assert list(tmp_path.iterdir()) == []


def test_the_copyright_year_comes_from_the_today_argument_not_the_clock():
    p2031 = page_of(snapshot_rows(), today=date(2031, 1, 1))
    p2026 = page_of(snapshot_rows(), today=SEPT_11)
    assert "© 2031" in p2031 and "© 2026" not in p2031
    assert "© 2026" in p2026 and "2031" not in p2026
