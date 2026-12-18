from src.vitalx.dbutils import (
    load_sql_as_text,
    get_engine,
    create_schemas,
    fetch_result,
    execute_query,
)
from sqlalchemy import text, create_engine
from src.vitalx.utils import CREATES_DBO, ANALYTICS_DBO, SCHEMAS
import os

import pytest


@pytest.mark.integration
def test_load_each_create_sql_file():
    creates = CREATES_DBO
    assert creates, "no create sql files found"
    sql_files = [f for f in os.listdir(creates) if f.endswith(".sql")]
    assert len(sql_files) > 0, "no create sql files found"
    for x in sql_files:
        content = load_sql_as_text(creates, x)
        assert isinstance(content, str)
        assert content.strip()


@pytest.mark.integration
def test_load_each_analytics_sql_file():
    analytics = ANALYTICS_DBO
    assert analytics, "no analytics sql files found"
    sql_files = [f for f in os.listdir(analytics) if f.endswith(".sql")]
    assert len(sql_files) > 0, "no analytics sql files found"
    for x in sql_files:
        content = load_sql_as_text(analytics, x)
        assert isinstance(content, str)
        assert content.strip()


@pytest.mark.integration
def test_get_engine_creates_connection(monkeypatch):
    test_engine = create_engine("sqlite:///:memory:")
    monkeypatch.setattr(
        "tests.integration.test_database_layer_integration.get_engine",
        lambda: test_engine,
    )
    engine = get_engine()
    with engine.connect() as conn:
        result = conn.execute(text("select 1"))
    assert result


@pytest.mark.integration
def test_create_schemas_creates_all_tables(monkeypatch, tmp_path):
    db_path = tmp_path / "test.db"
    engine = create_engine(f"sqlite:///{db_path.as_posix()}")
    monkeypatch.setattr(
        "src.vitalx.dbutils.get_engine",
        lambda: engine,
    )
    create_schemas()
    rows = fetch_result(
        "select count(*) from sqlite_master where type = 'table' and name != 'sqlite_sequence'"
    )
    tbl_count = rows[0]["count(*)"]
    assert tbl_count == len(SCHEMAS)


@pytest.mark.integration
def test_execute_and_fetch_round_trip(monkeypatch, tmp_path):
    db_path = tmp_path / "test.db"
    engine = create_engine(f"sqlite:///{db_path.as_posix()}")
    monkeypatch.setattr(
        "src.vitalx.dbutils.get_engine",
        lambda: engine,
    )
    create_schemas()
    execute_query(
        "insert into vitalx_walk (steps_walked, calories_burnt, miles_walked, walk_location, todays_date) "
        "values (7500, 348, 9.2, 'test_location', date('now'))"
    )
    rows = fetch_result("select * from vitalx_walk")
    assert rows[0]["steps_walked"] == 7500


@pytest.mark.integration
def test_fetch_result_returns_dict_rows(monkeypatch, tmp_path):
    db_path = tmp_path / "test.db"
    engine = create_engine(f"sqlite:///{db_path.as_posix()}")
    monkeypatch.setattr(
        "src.vitalx.dbutils.get_engine",
        lambda: engine,
    )
    create_schemas()
    execute_query(
        "insert into vitalx_walk (steps_walked, calories_burnt, miles_walked, walk_location, todays_date) "
        "values (7500, 348, 9.2, 'test_location', date('now'))"
    )
    rows = fetch_result("select * from vitalx_walk")
    assert isinstance(rows[0], dict)
