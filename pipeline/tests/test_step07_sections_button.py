"""Brief 3-01: the "Sections" button hides and shows the filters on every screen size. Tests read the page as text."""
import copy
import re

import pytest

import common
import step07_render as s7
from datetime import date

SEPT_11 = date(2026, 9, 11)
PHONE = "@media (max-width:640px){"
WIDE = "@media (min-width:641px){"
BUTTON = ('<button type="button" class="sections-btn" id="sections-btn" aria-expanded="false" '
          'aria-controls="panel">Sections <span aria-hidden="true">▾</span></button>')


@pytest.fixture(scope="module")
def page():
    rows = copy.deepcopy(common.load_snapshot("dataset-2026-09-11.json"))
    return s7.build_page(rows, site_url="https://example.test", checked_on="11 Sep 2026",
                         checked_n=6268, today=SEPT_11, built=SEPT_11)


def block_after(text, opener):
    """The text inside the block that starts with `opener`, found by matching braces."""
    start = text.index(opener) + len(opener)
    depth = 1
    i = start
    while depth:
        c = text[i]
        depth += (c == "{") - (c == "}")
        i += 1
    return text[start:i - 1]


# --- 1. the button shows at every size ------------------------------------------------

def test_button_is_no_longer_hidden_on_wide_screens(page):
    assert ".sections-btn{display:none}" not in page


def test_button_look_applies_at_every_size_not_only_phones(page):
    before_phone = page[:page.index(PHONE)]
    assert ".sections-btn{display:flex" in before_phone


# --- 2. wide-screen block -------------------------------------------------------------

def test_wide_screen_block_exists_and_hides_filters_when_shut(page):
    assert WIDE in page
    assert ".controls.shut .panel{display:none}" in block_after(page, WIDE)


# --- 3. phone block unchanged ---------------------------------------------------------

@pytest.mark.parametrize("needle", [".controls.open .panel{display:flex}",
                                    ".controls.open .sections-btn{",
                                    ".panel{display:none;position:absolute",
                                    "section{scroll-margin-top:56px}"])
def test_phone_block_keeps_its_drop_down_rules(page, needle):
    assert needle in block_after(page, PHONE)


def test_phone_block_knows_nothing_about_shut(page):
    assert "shut" not in block_after(page, PHONE)


# --- 4. the script remembers the choice ------------------------------------------------

@pytest.mark.parametrize("needle", ["localStorage.getItem('rtp-legendado-sections')",
                                    "localStorage.setItem('rtp-legendado-sections',",
                                    "'shut'",
                                    "matchMedia('(max-width:640px)')"])
def test_script_remembers_the_sections_choice(page, needle):
    assert needle in page


# --- 5. markup unchanged ---------------------------------------------------------------

def test_button_markup_is_unchanged_and_appears_once(page):
    assert page.count(BUTTON) == 1


def test_panel_markup_is_unchanged_and_appears_once(page):
    assert page.count('<div class="panel" id="panel">') == 1


# --- 6. old comment gone ---------------------------------------------------------------

def test_old_comment_saying_desktop_never_shows_the_button_is_gone(page):
    assert "Desktop never shows the button" not in page


# --- 7. unchanged behaviour (these pass before the code too) ---------------------------

@pytest.mark.parametrize("key", ["rtp-legendado-theme", "rtp-legendado-sort"])
def test_existing_storage_keys_are_still_there(page, key):
    assert key in page


def test_page_has_no_unfilled_slot(page):
    assert not re.search(r"\{\{[A-Z][A-Z0-9_]*", page)
