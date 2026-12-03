from vitalx.extraction import TABLE_SQL_MAPPING, export_tables_to_spreadsheets
from vitalx.dbutils import fetch_result
from vitalx.utils import SCHEMAS, EXPORTS_FOLDER
from unittest.mock import MagicMock
import re


def test_table_sql_mapping_has_four_tables():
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
    mock_data = MagicMock()
    monkeypatch.setattr("src.vitalx.extraction.fetch_result", lambda query: mock_data)
    monkeypatch(EXPORTS_FOLDER, tmp_path)
    csv_files = list(tmp_path.glob("*.csv"))
    assert len(csv_files) > 0, "No CSV file was created"
    # carry on from here


def test_export_raises_csv_export_error_when_csv_empty(monkeypatch, tmp_path):
    """
    If an exported CSV is empty (0 bytes), export_tables_to_spreadsheets
    should raise CsvExportError.
    Hint: mock to_csv to create an empty file, or mock os.path.getsize to return 0.
    """
    pass


def test_cleanup_old_csvs_deletes_old_files(tmp_path, monkeypatch):
    """
    cleanup_old_csvs should delete CSV files older than retention_days.
    Hint: create old CSV files (set mtime in the past) and recent files,
    then call cleanup_old_csvs and verify old ones are gone.
    """
    pass


def test_cleanup_old_csvs_keeps_recent_files(tmp_path, monkeypatch):
    """
    cleanup_old_csvs should NOT delete files newer than retention_days.
    """
    pass


def test_cleanup_old_csvs_default_retention_is_seven_days():
    """
    The default retention_days parameter should be 7.
    Hint: check the function signature default.
    """
    pass


def test_export_calls_cleanup_after_exporting(monkeypatch, tmp_path):
    """
    export_tables_to_spreadsheets should call cleanup_old_csvs after exporting all tables.
    Hint: mock cleanup_old_csvs and assert it was called.
    """
    pass
