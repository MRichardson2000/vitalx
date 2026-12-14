import pandas as pd
from api.openmeteo.weather_api import (
    get_weather_data,
    ensure_table_exists,
    write_to_db,
    weather_converter,
)
from vitalx.service import insert_weather
from vitalx.exceptions import DatabaseError
import pytest
from unittest.mock import MagicMock
from vitalx.vitalx import Weather
from datetime import datetime
from dataclasses import fields
import pandas as pd


@pytest.fixture
def sample_weather_data():
    return Weather(
        5,
        10,
        datetime(2026, 12, 4, 8, 27, 0),
        datetime(2026, 12, 4, 18, 41, 0),
        10,
        0,
        3,
        datetime.now(),
    )


def test_get_weather_data_returns_dataframe(sample_weather_data):
    mock_client = MagicMock()
    mock_client.weather.return_value.get_weather_data.return_value = sample_weather_data
    result = get_weather_data(mock_client)
    assert isinstance(result, pd.DataFrame)


def test_get_weather_data_has_expected_columns(sample_weather_data):
    mock_client = MagicMock()
    mock_client.weather.return_value.get_weather_data.return_value = sample_weather_data
    result_df = get_weather_data(mock_client)
    dataclass_columns = [f.name for f in fields(Weather)]
    assert list(result_df.columns) == dataclass_columns


def test_ensure_table_exists_executes_create_sql(monkeypatch):
    mock_load_sql = MagicMock(return_value="create table weather (...)")
    mock_execute_query = MagicMock()
    monkeypatch.setattr("api.openmeteo.weather_api.load_sql_as_text", mock_load_sql)
    monkeypatch.setattr("api.openmeteo.weather_api.execute_query", mock_execute_query)
    ensure_table_exists()
    mock_load_sql.assert_called_once_with("create_weather_table.sql")
    mock_execute_query.assert_called_once_with("create table weather (...)")


def test_write_to_db_calls_ensure_table_exists(monkeypatch):
    mock_ensure_table_exists = MagicMock()
    mock_insert_weather = MagicMock()
    monkeypatch.setattr(
        "api.openmeteo.weather_api.ensure_table_exists", mock_ensure_table_exists
    )
    monkeypatch.setattr("api.openmeteo.weather_api.insert_weather", mock_insert_weather)
    write_to_db()
    mock_ensure_table_exists.assert_called_once()
    mock_insert_weather.assert_called_once()


def test_write_to_db_calls_insert_weather(monkeypatch):
    mock_get_weather_data = MagicMock()
    mock_insert_weather = MagicMock()
    monkeypatch.setattr(
        "api.openmeteo.weather_api.get_weather_data", mock_get_weather_data
    )
    monkeypatch.setattr("api.openmeteo.weather_api.insert_weather", mock_insert_weather)
    write_to_db()
    mock_insert_weather.assert_called_once()
    args, _ = mock_insert_weather.call_args
    passed_args = args[0]
    assert isinstance(passed_args, Weather)


def test_write_to_db_raises_value_error_when_dataframe_empty(monkeypatch):
    mock_get_weather_data = MagicMock(return_value=None)
    monkeypatch.setattr(
        "api.openmeteo.weather_api.get_weather_data", mock_get_weather_data
    )
    with pytest.raises(ValueError):
        get_weather_data()


def test_write_to_db_raises_database_error_on_insert_failure(monkeypatch):
    mock_weather_data = MagicMock()

    def failing_execute_query(sql, params):
        raise Exception("connection lost")

    monkeypatch.setattr("vitalx.service.execute_query", failing_execute_query)
    with pytest.raises(DatabaseError):
        insert_weather(mock_weather_data)


def test_weather_conversion(sample_weather_data):
    weather_series = pd.Series(
        {
            "date": sample_weather_data.todays_date,
            "temperature_2m_min": float(sample_weather_data.temperature_2m_min),
            "temperature_2m_max": float(sample_weather_data.temperature_2m_max),
            "sunrise": sample_weather_data.sunrise.timestamp(),
            "sunset": sample_weather_data.sunset.timestamp(),
            "daylight_duration": sample_weather_data.daylight_duration * 3600,
            "snowfall_sum": float(sample_weather_data.snowfall_sum),
            "rain_sum": float(sample_weather_data.rain_sum),
        }
    )
    result = weather_converter(weather_series)
    assert result == sample_weather_data
