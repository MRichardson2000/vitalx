from src.vitalx.extraction import (
    TABLE_SQL_MAPPING,
    ensure_exports_folder_exists,
    create_csvs,
    export_tables_to_spreadsheets,
    cleanup_old_csvs,
)
from sqlalchemy import create_engine, text
from src.vitalx.pg_backup import perform_daily_pg_backup
from src.vitalx.csv_backup import import_spreadsheets_to_database
import gzip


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
    """
    CSV files older than 7 days should be deleted by cleanup_old_csvs.
    Hint: create CSV files with mtime 8+ days ago, call cleanup_old_csvs,
    verify they're gone.
    """
    pass


def test_cleanup_old_pg_backups_removes_files_older_than_seven_days(
    tmp_path, monkeypatch
):
    """
    .sql.gz backup files older than 7 days should be deleted.
    Hint: similar to test_cleanup_old_csvs but for pg backups.
    """
    pass


def test_export_raises_on_database_failure(monkeypatch, tmp_path):
    """
    If fetch_result raises during export, CsvExportError should be raised.
    Hint: mock fetch_result to raise an exception.
    """
    pass


def test_import_raises_on_missing_folder(monkeypatch):
    """
    If EXPORTS_FOLDER doesn't exist, import_spreadsheets_to_database
    should raise FileNotFoundError.
    """
    pass
