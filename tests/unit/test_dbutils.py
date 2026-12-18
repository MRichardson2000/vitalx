from vitalx.dbutils import (
    get_engine,
    fetch_result,
    execute_query,
    load_sql_as_text,
    create_schemas,
)
from vitalx.exceptions import DatabaseError, ReadSqlAsTextError
import pytest
from sqlalchemy import create_engine
from unittest.mock import MagicMock
from datetime import datetime
from pathlib import Path
from vitalx.utils import SCHEMAS


def test_get_engine_returns_engine(monkeypatch):
    test_engine = create_engine("sqlite:///:memory:")
    monkeypatch.setattr("vitalx.dbutils.get_engine", lambda: test_engine)
    engine = get_engine()
    assert hasattr(engine, "connect")
    assert callable(engine.connect)


def test_fetch_result_returns_list_of_dicts(monkeypatch, mock_db_engine):
    # create the mock result - the list of dict[str,Any]
    mock_result = MagicMock()
    # create mappings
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
    # create the mock connection
    mock_conn = MagicMock()
    mock_conn.execute.return_value = mock_result
    mock_db_engine.begin.return_value.__enter__.return_value = mock_conn
    monkeypatch.setattr("vitalx.dbutils.get_engine", lambda: mock_db_engine)
    result = fetch_result("test query")
    assert isinstance(result, (list))
    assert all(isinstance(item, dict) for item in result)


def test_fetch_result_raises_database_error_on_failure(monkeypatch, mock_db_engine):
    mock_conn = MagicMock()
    mock_conn.execute.side_effect = Exception("Database Failure")
    mock_db_engine.begin.return_value.__enter__.return_value = mock_conn
    monkeypatch.setattr("vitalx.dbutils.get_engine", lambda: mock_db_engine)
    with pytest.raises(DatabaseError):
        fetch_result("test_query")


def test_execute_query_executes_without_return(monkeypatch, mock_db_engine):
    mock_conn = MagicMock()
    mock_db_engine.begin.return_value.__enter__.return_value = mock_conn
    monkeypatch.setattr("vitalx.dbutils.get_engine", lambda: mock_db_engine)
    result = execute_query("test_query")
    assert not result
    mock_conn.execute.assert_called_once()


def test_execute_query_raises_database_error_on_failure(monkeypatch, mock_db_engine):
    mock_conn = MagicMock()
    mock_conn.execute.side_effect = Exception("Database Failure")
    mock_db_engine.begin.return_value.__enter__.return_value = mock_conn
    monkeypatch.setattr("vitalx.dbutils.get_engine", lambda: mock_db_engine)
    with pytest.raises(DatabaseError):
        execute_query("test_query")


def test_load_sql_as_text_returns_file_contents(tmp_path):
    sql_file = tmp_path / "test_sql_file.sql"
    sql_file.write_text("select * from vitalx_walk")
    result = load_sql_as_text(tmp_path, sql_file.name)
    assert result == "select * from vitalx_walk"


def test_load_sql_as_text_raises_on_missing_file():
    with pytest.raises(ReadSqlAsTextError):
        load_sql_as_text(Path("non_path"), "non_file")


def test_create_schemas_executes_all_tables(monkeypatch):
    mock_load_sql = MagicMock(return_value="create table mock_table (...);")
    mock_execute = MagicMock()
    monkeypatch.setattr("vitalx.dbutils.load_sql_as_text", mock_load_sql)
    monkeypatch.setattr("vitalx.dbutils.execute_query", mock_execute)
    create_schemas()
    assert mock_execute.call_count == len(SCHEMAS)
