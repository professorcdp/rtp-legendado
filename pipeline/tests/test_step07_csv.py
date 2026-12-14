"""Step 7: csv_table() gives the spreadsheet as a header row plus one row per program."""
import copy

import common
import step07_render as s7

HEADER = ["Section", "Program", "English title", "Episodes", "Latest episode",
          "Portugal-only license", "Note", "Description (PT)", "Description (EN)", "Link",
          "Recent episodes captioned", "First seen"]
SECTION_COUNTS = {"series": 72, "film": 55, "fun": 34, "lang": 7, "stage": 2, "docs": 227,
                  "nature": 64, "mag": 36, "food": 3, "kids": 48, "music": 29, "intl": 40,
                  "foreign": 32}


def snapshot_rows():
    return copy.deepcopy(common.load_snapshot("dataset-2026-09-11.json"))


def made_up(**over):
    r = {"s": "series", "n": "Série A", "u": "https://example.test/a", "d": "05 Sep 2026",
         "dk": "20260905", "e": 5, "x": "Descrição", "xe": "Description", "ne": "Series A"}
    r.update(over)
    return r


def eps_cell(**over):
    table = s7.csv_table([made_up(**over)])
    return str(table[1][3])


# --- the snapshot ---------------------------------------------------------------------

def test_snapshot_gives_650_lists_of_12_cells_with_the_exact_header():
    table = s7.csv_table(snapshot_rows())
    assert len(table) == 650
    assert all(isinstance(row, list) and len(row) == 12 for row in table)
    assert table[0] == HEADER


def test_snapshot_section_cells_match_the_known_counts():
    table = s7.csv_table(snapshot_rows())
    cells = [row[0] for row in table[1:]]
    for key, n in SECTION_COUNTS.items():
        assert cells.count(s7.CSV_LABELS[key]) == n, key


def test_snapshot_rows_come_in_section_order():
    table = s7.csv_table(snapshot_rows())
    label_pos = {s7.CSV_LABELS[s[0]]: i for i, s in enumerate(s7.SECTIONS)}
    positions = [label_pos[row[0]] for row in table[1:]]
    assert positions == sorted(positions)


def test_snapshot_has_no_portugal_only_cell_set_to_yes():
    table = s7.csv_table(snapshot_rows())
    assert {row[5] for row in table[1:]} == {"no"}


def test_five_portugal_only_rows_give_five_yes_cells():
    rows = snapshot_rows()
    for r in rows[:5]:
        r["pt"] = 1
    table = s7.csv_table(rows)
    assert [row[5] for row in table[1:]].count("yes") == 5
    assert [row[5] for row in table[1:]].count("no") == 644


# --- made-up rows ---------------------------------------------------------------------

def test_episodes_cell_says_film_for_a_film():
    assert eps_cell(s="film", e=1) == "film"


def test_episodes_cell_says_special_when_there_are_no_episodes():
    assert eps_cell(e=0) == "special"


def test_episodes_cell_says_12_plus_from_12_episodes():
    assert eps_cell(e=12) == "12+"
    assert eps_cell(e=30) == "12+"


def test_episodes_cell_shows_the_number_below_12():
    assert eps_cell(e=11) == "11"
    assert eps_cell(e=1) == "1"


def test_recent_episodes_captioned_cell_is_captioned_over_checked():
    table = s7.csv_table([made_up(cov=[9, 10])])
    assert table[1][10] == "9/10"
    assert s7.csv_table([made_up()])[1][10] == ""


def test_first_seen_is_the_last_cell():
    table = s7.csv_table([made_up(fs="2026-09-08")])
    assert table[1][11] == "2026-09-08"
    assert s7.csv_table([made_up()])[1][11] == ""


def test_note_joins_the_tag_and_the_captions_last_confirmed_date():
    table = s7.csv_table([made_up(tag="Rever", grace="2026-10-15")])
    assert table[1][6] == "Rever; captions last confirmed 15 Oct"


def test_made_up_row_cells_are_in_the_published_order():
    row = s7.csv_table([made_up(pt=1)])[1]
    assert row == ["Portuguese TV series", "Série A", "Series A", row[3], "05 Sep 2026", "yes", "",
                   "Descrição", "Description", "https://example.test/a", "", ""]
    assert str(row[3]) == "5"
