from src.vitalx.extraction import (
    TABLE_SQL_MAPPING,
    ensure_exports_folder_exists,
    create_csvs,
    export_tables_to_spreadsheets,
    cleanup_old_csvs,
)
from src.vitalx.dbutils import fetch_result
from src.vitalx.exceptions import DatabaseError
from sqlalchemy import create_engine, text
from src.vitalx.pg_backup import perform_daily_pg_backup, cleanup_old_pg_backups
from src.vitalx.csv_backup import import_spreadsheets_to_database
from unittest.mock import MagicMock
import pytest
from datetime import datetime
import gzip
import os
import time


sample_walk_sql_data = [
    {
        "steps_walked": 7500,
        "calories_burnt": 387,
        "miles_walked": 6.8,
        "walk_location": "test",
    },
    {
        "steps_walked": 7800,
        "calories_burnt": 407,
        "miles_walked": 7.6,
        "walk_location": "test2",
    },
    {
        "steps_walked": 6900,
        "calories_burnt": 351,
        "miles_walked": 5.9,
        "walk_location": "test3",
    },
]


def test_export_then_import_round_trip(monkeypatch, tmp_path):
    exports_dir = tmp_path / "exports"
    monkeypatch.setattr("src.vitalx.extraction.EXPORTS_FOLDER", exports_dir)
    monkeypatch.setattr(
        "src.vitalx.extraction.fetch_result", lambda sql: sample_walk_sql_data
    )
    export_tables_to_spreadsheets()
    db_path = tmp_path / "test.db"
    engine = create_engine(f"sqlite:///:{db_path.as_posix()}")
    monkeypatch.setattr("src.vitalx.csv_backup.get_engine", lambda: engine)
    import_spreadsheets_to_database(folder=exports_dir)
    with engine.connect() as conn:
        rows = conn.execute(text("select * from vitalx_walk")).mappings().all()
    assert len(rows) == len(sample_walk_sql_data)
    assert rows[0]["steps_walked"] == 7500


def test_export_creates_expected_number_of_csvs(monkeypatch, tmp_path):
    exports_dir = tmp_path / "exports"
    monkeypatch.setattr("src.vitalx.extraction.EXPORTS_FOLDER", exports_dir)
    monkeypatch.setattr(
        "src.vitalx.extraction.fetch_result", lambda sql: sample_walk_sql_data
    )
    export_tables_to_spreadsheets()
    assert len(list(exports_dir.glob("*.csv"))) == 4


def test_pg_backup_creates_valid_gz_file(monkeypatch, tmp_path):
    backup_dir = tmp_path / "backups"
    monkeypatch.setattr("src.vitalx.pg_backup.BACKUP_DIR", backup_dir)
    # lambda folder, file: is what it was before
    monkeypatch.setattr(
        "src.vitalx.pg_backup.load_sql_as_text", lambda _: "select * from test_db"
    )
    # [0] because we only want 1 row not 3 from the sample data
    monkeypatch.setattr(
        "src.vitalx.pg_backup.fetch_result", lambda _: [sample_walk_sql_data[0]]
    )
    perform_daily_pg_backup()
    gz_files = list(backup_dir.glob("*.sql.gz"))
    assert len(gz_files) == 1
    raw_bytes = gz_files[0].read_bytes()
    gzip.decompress(raw_bytes).decode("utf-8")
    assert "insert into" in raw_bytes
    assert 7500 in raw_bytes


def test_cleanup_old_csvs_removes_files_older_than_seven_days(tmp_path, monkeypatch):
    monkeypatch.setattr("src.vitalx.extraction.EXPORTS_FOLDER", tmp_path)
    csv_1 = tmp_path / "test_csv_1.csv"
    csv_2 = tmp_path / "test_csv_2.csv"
    csv_3 = tmp_path / "test_csv_3.csv"
    six_days_old = time.time() - (8 * 24 * 60 * 60)
    eight_days_old = time.time() - (9 * 24 * 60 * 60)
    nine_days_old = time.time() - (10 * 24 * 60 * 60)
    os.utime(csv_1, (six_days_old, six_days_old))
    os.utime(csv_2, (eight_days_old, eight_days_old))
    os.utime(csv_3, (nine_days_old, nine_days_old))
    cleanup_old_csvs()
    assert not csv_1
    assert not csv_2
    assert not csv_3


def test_cleanup_old_pg_backups_removes_files_older_than_seven_days(
    tmp_path, monkeypatch
):
    monkeypatch.setattr("src.vitalx.pg_backup.BACKUP_DIR", tmp_path)
    gz_file = tmp_path / "test.sql.gz"
    eight_days_old = time.time() - (8 * 24 * 60 * 60)
    os.utime(gz_file, (eight_days_old, eight_days_old))
    cleanup_old_pg_backups()
    assert not gz_file


def test_export_raises_on_database_failure(mock_db_engine):
    mock_result = MagicMock()
    mock_result.mappings.return_value.all.return_value = [
        {
            "id": 1,
            "steps_walked": 7500,
            "calories_burnt": 352,
            "miles_walked": 6.2,
            "walk_location": "mock_location",
            "todays_date": datetime.now().date(),
        }
    ]
    mock_conn = MagicMock()
    mock_conn.execute.return_value = mock_result
    mock_db_engine.begin.return_value.__enter__.return_value = mock_conn
    with pytest.raises(DatabaseError):
        fetch_result("")
