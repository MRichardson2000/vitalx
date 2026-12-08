from vitalx.extraction import TABLE_SQL_MAPPING, export_tables_to_spreadsheets, cleanup_old_csvs
from vitalx.exceptions import CsvExportError
from vitalx.dbutils import fetch_result
from vitalx.utils import SCHEMAS, EXPORTS_FOLDER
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
    monkeypatch.setattr(EXPORTS_FOLDER, tmp_path)
    mock_load_sql = MagicMock(return_value="select * from vitalx_walk")
    monkeypatch.setattr("src.vitalx.extraction.load_sql_as_text", mock_load_sql)
    mock_fetch_result = MagicMock()
    monkeypatch.setattr("src.vitalx.extraction.fetch_result", mock_fetch_result)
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
    monkeypatch.setattr(EXPORTS_FOLDER, tmp_path)
    mock_fetch_result = MagicMock()
    monkeypatch.setattr("src.vitalx.extraction.fetch_result", mock_fetch_result)
    export_tables_to_spreadsheets()
    pattern = r"^.+_\d{4}-\d{2}-\d{2}\.csv$"
    csv_files = list(tmp_path.glob("*.csv"))
    assert len(csv_files) > 0, "No CSV files were created"
    for file_path in csv_files:
        assert re.match(pattern, file_path.name), (
            f"Filename '{file_path.name}' does not match pattern <table>_<YYYY-MM-DD>.csv"
        )


def test_export_csv_contains_expected_data(monkeypatch, tmp_path):
    mock_fetch_result = MagicMock()
    monkeypatch.setattr("src.vitalx.extraction.fetch_result", mock_fetch_result)
    monkeypatch(EXPORTS_FOLDER, tmp_path)
    export_tables_to_spreadsheets()
    csv_files = list(tmp_path.glob("*.csv"))
    assert len(csv_files) > 0, "No CSV file was created"


def sample_sql():
    return [
        {
            "col": "data"
        }
    ]


def mock_to_csv(path, **kwargs):
    """Creates a 0mb file"""
    with open(path, "w") as f:
        f.write("")


def test_export_raises_csv_export_error_when_csv_empty(monkeypatch, tmp_path):
    monkeypatch.setattr("src.vitalx.extraction.EXPORTS_FOLDER", tmp_path)
    monkeypatch.setattr("src.vitalx.extraction.fetch_result", sample_sql())
    mock_file = tmp_path / "mock_csv.csv"
    mock_file.touch()
    monkeypatch.setattr(pd.DataFrame, "to_csv", mock_to_csv)
    with pytest.raises(CsvExportError):
        export_tables_to_spreadsheets()

def test_cleanup_old_csvs_deletes_old_files(tmp_path, monkeypatch):
    monkeypatch.setattr("src.vitalx.extraction.EXPORTS_FOLDER", tmp_path)
    csv_file = tmp_path / "test_csv.csv"
    retention_time = time.time() - (8 * 24 * 60 * 60)
    os.utime(csv_file, (retention_time, retention_time))
    cleanup_old_csvs()
    assert not csv_file
    

def test_cleanup_old_csvs_keeps_recent_files(tmp_path, monkeypatch):
    monkeypatch.setattr("src.vitalx.extraction.EXPORTS_FOLDER", tmp_path)
    csv_file_1 = tmp_path / "test_csv.csv"
    csv_file_2 = tmp_path / "test_csv_2.csv"
    csv_file_3 = tmp_path / "test_csv_3.csv"
    retention_time = time.time() - (8 * 24 * 60 * 60)
    one_day_old = time.time() - (8 * 24 * 60)
    two_days_old = time.time() - (8 * 24 * 60 * 2)
    os.utime(csv_file_1, (retention_time, retention_time))
    os.utime(csv_file_2, (one_day_old, one_day_old))
    os.utime(csv_file_3, (two_days_old, two_days_old))
    cleanup_old_csvs()
    assert not csv_file_1
    assert csv_file_2
    assert csv_file_3
    


def test_cleanup_old_csvs_default_retention_is_seven_days(n: int = 7):
    """
    default retention is 7 so it should be set to 7 in the function
    To make changes easier later on I've passed in n so I'll just 
    change the val in the func if needed
    """
    sig = inspect.signature(cleanup_old_csvs)
    assert sig.parameters["retention_days"].default == n


