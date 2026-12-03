from vitalx.dbutils import (
    get_engine,
    fetch_result,
    execute_query,
    load_sql_as_text,
    create_schemas,
)
from vitalx.exceptions import DatabaseError, ReadSqlAsTextError
import pytest
from unittest.mock import MagicMock
from datetime import datetime
from pathlib import Path
from vitalx.utils import SCHEMAS


def test_get_engine_returns_engine(monkeypatch):
    monkeypatch.setattr("DATABASE_URL", "sqlite:///:memory")
    engine = get_engine()
    assert hasattr(engine, "connect")
    assert callable(engine.connect)


def test_fetch_result_returns_list_of_dicts(mock_db_engine):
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
    # using the mock db engine in conftest
    mock_db_engine.begin.return_value.__enter__.return_value = mock_conn
    # patch get_engine into the module so we can return our mock engine
    result = fetch_result(
        "I don't know if not putting a query here will break this so here is some text"
    )
    assert isinstance(result, (list))
    assert all(isinstance(item, dict) for item in result)


def test_fetch_result_raises_database_error_on_failure(mock_db_engine):
    mock_conn = MagicMock()
    mock_conn.execute.side_effect = Exception("Database Failure")
    mock_db_engine.begin.return_value.__enter__.return_value = mock_conn
    with pytest.raises(DatabaseError):
        fetch_result("test_query")


def test_execute_query_executes_without_return(mock_db_engine):
    mock_conn = MagicMock()
    mock_db_engine.begin.return_value.__enter__.return_value = mock_conn
    result = execute_query("test_query")
    assert not result
    mock_conn.execute.assert_called_once()


def test_execute_query_raises_database_error_on_failure(mock_db_engine):
    mock_conn = MagicMock()
    mock_conn.execute.side_effect = Exception("Database Failure")
    mock_db_engine.begin.return_value.__enter__.return_value = mock_conn
    with pytest.raises(DatabaseError):
        execute_query("test_query")


def test_load_sql_as_text_returns_file_contents(tmp_path):
    sql_file = tmp_path / "test_sql_file.sql"
    sql_file.write_text("select * from vitalx_walk")
    result = load_sql_as_text(tmp_path, sql_file)
    assert result == "select * from vitalx_walk"


def test_load_sql_as_text_raises_on_missing_file():
    with pytest.raises(ReadSqlAsTextError):
        load_sql_as_text(Path("non_path"), "non_file")


def test_create_schemas_executes_all_tables(monkeypatch):
    """
    create_schemas should load and execute all four CREATE TABLE SQL files.
    Hint: mock load_sql_as_text and execute_query, then verify execute_query
    was called 4 times (once per table).
    """
    mock_load_sql = MagicMock(return_value="create table mock_table (...);")
    mock_execute = MagicMock()
    monkeypatch.setattr("src.vitalx.dbutils.load_sql_as_text", mock_load_sql)
    monkeypatch.setattr("src.vitalx.dbutils.execute_query", mock_execute)
    create_schemas()
    assert mock_execute.call_count == len(SCHEMAS)
