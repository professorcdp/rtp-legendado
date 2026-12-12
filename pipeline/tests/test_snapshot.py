"""The September snapshot loader."""
import pytest

import common


def test_snapshot_folder_is_pipeline_snapshot():
    assert common.SNAPSHOT == common.ROOT / "snapshot"


def test_snapshot_has_649_rows_each_with_section_title_and_link():
    rows = common.load_snapshot("dataset-2026-09-11.json")
    assert isinstance(rows, list)
    assert len(rows) == 649
    for row in rows:
        for key in ("s", "n", "u"):
            assert row.get(key), f"row missing {key}: {row}"


def test_missing_snapshot_file_raises_file_not_found():
    with pytest.raises(FileNotFoundError):
        common.load_snapshot("no-such-file.json")
