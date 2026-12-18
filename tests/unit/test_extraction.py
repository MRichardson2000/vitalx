from vitalx.extraction import (
    TABLE_SQL_MAPPING,
    export_tables_to_spreadsheets,
    cleanup_old_csvs,
)
from src.vitalx.exceptions import CsvExportError
from vitalx.utils import SCHEMAS
from unittest.mock import MagicMock
import inspect
import pytest
import pandas as pd
import re
import time
import os


def test_table_sql_mapping_has_correct_n_tables():
    """Both of these should be the same length - db tables and csv exports. so if it fails it's easy to spot why and fix"""
    assert len(TABLE_SQL_MAPPING) == len(SCHEMAS)


def test_export_tables_creates_csv_for_each_table(monkeypatch, tmp_path):
    monkeypatch.setattr("vitalx.extraction.EXPORTS_FOLDER", tmp_path)
    mock_load_sql = MagicMock(return_value="select * from vitalx_walk")
    monkeypatch.setattr("vitalx.extraction.load_sql_as_text", mock_load_sql)
    mock_fetch_result = MagicMock(
        return_value=[
            {
                "steps_walked": 7500,
                "calories_burnt": 387,
                "miles_walked": 6.8,
                "walk_location": "test",
            }
        ]
    )
    monkeypatch.setattr("vitalx.extraction.fetch_result", mock_fetch_result)
    export_tables_to_spreadsheets()
    csv_files = list(tmp_path.glob("*.csv"))
    assert len(csv_files) == len(TABLE_SQL_MAPPING)
    assert len(csv_files) == len(SCHEMAS)


def test_export_csv_filename_format(monkeypatch, tmp_path):
    """
    regex establishes the pattern for the file name
    glob searches the temp folder for files ending in .csv
    we assert len > 0 otherwise raise a specific error
    then for each file path we look for matches
    """
    monkeypatch.setattr("vitalx.extraction.EXPORTS_FOLDER", tmp_path)
    mock_fetch_result = MagicMock(
        return_value=[
            {
                "steps_walked": 7500,
                "calories_burnt": 387,
                "miles_walked": 6.8,
                "walk_location": "test",
            }
        ]
    )
    monkeypatch.setattr("vitalx.extraction.fetch_result", mock_fetch_result)
    export_tables_to_spreadsheets()
    pattern = r"^.+_\d{4}-\d{2}-\d{2}\.csv$"
    csv_files = list(tmp_path.glob("*.csv"))
    assert len(csv_files) > 0, "No CSV files were created"
    for file_path in csv_files:
        assert re.match(pattern, file_path.name), (
            f"Filename '{file_path.name}' does not match pattern <table>_<YYYY-MM-DD>.csv"
        )


def test_export_csv_contains_expected_data(monkeypatch, tmp_path):
    """
    regression test: EXPORTS_FOLDER must be redirected to tmp_path so no real
    CSV backups are written to the production exports folder.
    """
    exports_dir = tmp_path / "exports"
    monkeypatch.setattr("vitalx.extraction.EXPORTS_FOLDER", exports_dir)
    mock_fetch_result = MagicMock(
        return_value=[
            {
                "steps_walked": 7500,
                "calories_burnt": 387,
                "miles_walked": 6.8,
                "walk_location": "test",
            }
        ]
    )
    monkeypatch.setattr("vitalx.extraction.fetch_result", mock_fetch_result)
    export_tables_to_spreadsheets()
    csv_files = list(exports_dir.glob("*.csv"))
    assert len(csv_files) > 0, "No CSV file was created"
    for file_path in csv_files:
        assert file_path.read_text().strip(), f"{file_path.name} is empty"


def sample_sql():
    return [{"col": "data"}]


def mock_to_csv(self, path, **kwargs):
    """Creates a 0mb file"""
    with open(path, "w") as f:
        f.write("")


def test_export_raises_csv_export_error_when_csv_empty(monkeypatch, tmp_path):
    monkeypatch.setattr("vitalx.extraction.EXPORTS_FOLDER", tmp_path)
    monkeypatch.setattr("vitalx.extraction.fetch_result", lambda sql: sample_sql())
    mock_file = tmp_path / "mock_csv.csv"
    mock_file.touch()
    monkeypatch.setattr(pd.DataFrame, "to_csv", mock_to_csv)
    with pytest.raises(CsvExportError):
        export_tables_to_spreadsheets()


def test_cleanup_old_csvs_deletes_old_files(tmp_path, monkeypatch):
    monkeypatch.setattr("vitalx.extraction.EXPORTS_FOLDER", tmp_path)
    csv_file = tmp_path / "test_csv.csv"
    csv_file.touch()
    retention_time = time.time() - (8 * 24 * 60 * 60)
    os.utime(csv_file, (retention_time, retention_time))
    cleanup_old_csvs()
    assert not csv_file.exists()


def test_cleanup_old_csvs_keeps_recent_files(tmp_path, monkeypatch):
    monkeypatch.setattr("vitalx.extraction.EXPORTS_FOLDER", tmp_path)
    csv_file_1 = tmp_path / "test_csv.csv"
    csv_file_2 = tmp_path / "test_csv_2.csv"
    csv_file_3 = tmp_path / "test_csv_3.csv"
    csv_file_1.touch()
    csv_file_2.touch()
    csv_file_3.touch()
    one_day_old = time.time() - (1 * 24 * 60 * 60)
    two_days_old = time.time() - (2 * 24 * 60 * 60)
    three_days_old = time.time() - (3 * 24 * 60 * 60)
    os.utime(csv_file_1, (one_day_old, one_day_old))
    os.utime(csv_file_2, (two_days_old, two_days_old))
    os.utime(csv_file_3, (three_days_old, three_days_old))
    cleanup_old_csvs()
    assert csv_file_1.exists()
    assert csv_file_2.exists()
    assert csv_file_3.exists()


def test_cleanup_old_csvs_default_retention_is_seven_days(n: int = 7):
    """
    default retention is 7 so it should be set to 7 in the function
    To make changes easier later on I've passed in n so I'll just
    change the val in the func if needed
    """
    sig = inspect.signature(cleanup_old_csvs)
    assert sig.parameters["retention_days"].default == n
