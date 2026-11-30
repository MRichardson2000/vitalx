import os
from vitalx.csv_backup import (
    import_spreadsheets_to_database,
    check_exports_folder_exists,
    validate_df,
    drop_id_column,
    find_files,
)
from pathlib import Path
import pytest
from sqlalchemy import create_engine, text
import pandas as pd


def test_check_folder_exists():
    result = check_exports_folder_exists(Path("no_folder_test"))
    assert not result


def test_find_files(tmp_path):
    csv_1 = tmp_path / "walk_b.csv"
    csv_1.write_text("steps\n7031")
    os.utime(csv_1, (100, 100))
    csv_2 = tmp_path / "walk_a.csv"
    csv_2.write_text("steps\n7097")
    os.utime(csv_2, (200, 200))
    result = find_files("vitalx_walk", tmp_path)
    assert result == csv_2


def test_validate_df():
    df = pd.DataFrame()
    with pytest.raises(ValueError):
        validate_df(df, "intentionally_blank_csv.csv")


def test_drop_id_column():
    _dict = {"id": 5, 1: 100, 2: 200, 3: 300}
    df = pd.DataFrame(_dict)
    df = drop_id_column(df)
    assert "id" not in df.colummns


def test_import_routine(monkeypatch, tmp_path):
    csv_file = tmp_path / "vitalx_walk_20260330.csv"
    csv_file.write_text("id,steps\n1,5000\n2,7500\n")
    test_engine = create_engine("sqlite:///:memory:")
    with test_engine.begin() as conn:
        conn.execute(text("create table vitalx_walk (steps integer);"))
    monkeypatch.setattr("src.vitalx.csv_backup.EXPORTS_FOLDER", tmp_path)
    monkeypatch.setattr("src.vitalx.csv_backup.get_engine", lambda: test_engine)
    import_spreadsheets_to_database(tmp_path)
    with test_engine.connect() as conn:
        result = conn.execute(text("select steps from vitalx_walk;")).fetchall()
        schema = conn.execute(text("pragma table_info(vitalx_walk;)")).fetchall()

        column_names = [row[1] for row in schema]
    assert len(result) == 2
    assert result[0][0] == 5000
    assert "id" not in column_names
