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
from unittest.mock import MagicMock, patch
from vitalx.vitalx import Weather
from datetime import datetime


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


@patch("api.openmeteo.weather_api.openmeteo_requests.Client")
def test_get_weather_data_returns_dataframe(mock_client_class):
    mock_client = MagicMock()
    mock_client_class.return_value = mock_client

    mock_response = MagicMock()
    mock_daily = MagicMock()
    mock_response.Daily.return_value = mock_daily

    def variables_side_effect(index):
        var = MagicMock()
        var.ValuesAsNumpy.return_value = [1]
        var.ValuesInt64AsNumpy.return_value = [1000000]
        return var

    mock_daily.Variables.side_effect = variables_side_effect

    mock_daily.Time.return_value = 1700000000
    mock_daily.TimeEnd.return_value = 1700003600
    mock_daily.Interval.return_value = 3600
    mock_response.Timezone.return_value.decode.return_value = "Europe/London"

    mock_client.weather_api.return_value = [mock_response]

    result = get_weather_data()
    assert isinstance(result, pd.DataFrame)


@patch("api.openmeteo.weather_api.openmeteo_requests.Client")
def test_get_weather_data_has_expected_columns(mock_client_class):
    mock_client = MagicMock()
    mock_client_class.return_value = mock_client

    mock_response = MagicMock()
    mock_daily = MagicMock()
    mock_response.Daily.return_value = mock_daily

    def variables_side_effect(index):
        var = MagicMock()
        var.ValuesAsNumpy.return_value = [1]
        var.ValuesInt64AsNumpy.return_value = [1000000]
        return var

    mock_daily.Variables.side_effect = variables_side_effect

    mock_daily.Time.return_value = 1700000000
    mock_daily.TimeEnd.return_value = 1700003600
    mock_daily.Interval.return_value = 3600
    mock_response.Timezone.return_value.decode.return_value = "Europe/London"

    mock_client.weather_api.return_value = [mock_response]

    result_df = get_weather_data()
    expected_columns = [
        "date",
        "temperature_2m_min",
        "temperature_2m_max",
        "sunrise",
        "sunset",
        "daylight_duration",
        "snowfall_sum",
        "rain_sum",
    ]
    assert list(result_df.columns) == expected_columns


def test_ensure_table_exists_executes_create_sql(monkeypatch):
    mock_load_sql = MagicMock(return_value="create table weather (...)")
    mock_execute_query = MagicMock()
    monkeypatch.setattr("api.openmeteo.weather_api.load_sql_as_text", mock_load_sql)
    monkeypatch.setattr("api.openmeteo.weather_api.execute_query", mock_execute_query)
    ensure_table_exists()
    mock_load_sql.assert_called_once()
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
    mock_df = MagicMock()
    mock_df.empty = False
    mock_row = MagicMock()
    mock_df.iloc.return_value = mock_row
    mock_get_weather_data.return_value = mock_df
    mock_insert_weather = MagicMock()
    mock_ensure_table_exists = MagicMock()
    mock_weather_converter = MagicMock(
        return_value=Weather(5, 10, None, None, 10, 0, 3, None)  # type: ignore
    )
    monkeypatch.setattr(
        "api.openmeteo.weather_api.get_weather_data", mock_get_weather_data
    )
    monkeypatch.setattr("api.openmeteo.weather_api.insert_weather", mock_insert_weather)
    monkeypatch.setattr(
        "api.openmeteo.weather_api.ensure_table_exists", mock_ensure_table_exists
    )
    monkeypatch.setattr(
        "api.openmeteo.weather_api.weather_converter", mock_weather_converter
    )
    write_to_db()
    mock_ensure_table_exists.assert_called_once()
    mock_insert_weather.assert_called_once()
    args, _ = mock_insert_weather.call_args
    passed_args = args[0]
    assert isinstance(passed_args, Weather)


def test_write_to_db_raises_value_error_when_dataframe_empty(monkeypatch):
    mock_get_weather_data = MagicMock()
    mock_df = MagicMock()
    mock_df.empty = True
    mock_get_weather_data.return_value = mock_df
    mock_ensure_table_exists = MagicMock()
    monkeypatch.setattr(
        "api.openmeteo.weather_api.get_weather_data", mock_get_weather_data
    )
    monkeypatch.setattr(
        "api.openmeteo.weather_api.ensure_table_exists", mock_ensure_table_exists
    )
    with pytest.raises(ValueError):
        write_to_db()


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
    assert result.temperature_2m_min == sample_weather_data.temperature_2m_min
    assert result.temperature_2m_max == sample_weather_data.temperature_2m_max
    assert result.daylight_duration == sample_weather_data.daylight_duration
    assert result.snowfall_sum == sample_weather_data.snowfall_sum
    assert result.rain_sum == sample_weather_data.rain_sum
