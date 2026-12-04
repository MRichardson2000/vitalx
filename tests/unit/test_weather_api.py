import pandas as pd
from api.openmeteo.weather_api import get_weather_data
import pytest
from unittest.mock import MagicMock
from vitalx.vitalx import Weather
from datetime import datetime
from dataclasses import fields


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
    """
    The dataclass fields function will list all the attributes in the dataclass
    We can then compare these to columns in the df
    They should match.
    """
    mock_client = MagicMock()
    mock_client.weather.return_value.get_weather_data.return_value = sample_weather_data
    result_df = get_weather_data(mock_client)
    dataclass_columns = [f.name for f in fields(Weather)]
    assert list(result_df.columns) == dataclass_columns


def test_ensure_table_exists_executes_create_sql(monkeypatch):
    """
    ensure_table_exists should load create_weather_table.sql and execute it.
    Hint: mock load_sql_as_text and execute_query, verify both were called.
    """
    pass


def test_write_to_db_calls_ensure_table_exists(monkeypatch):
    """
    write_to_db should call ensure_table_exists before inserting.
    Hint: mock ensure_table_exists and assert it was called.
    """
    pass


def test_write_to_db_calls_insert_weather(monkeypatch):
    """
    write_to_db should construct a Weather object and call insert_weather.
    Hint: mock get_weather_data and insert_weather, verify insert_weather
    was called with a Weather instance.
    """
    pass


def test_write_to_db_raises_value_error_when_dataframe_empty(monkeypatch):
    """
    When get_weather_data returns an empty DataFrame, write_to_db
    should raise ValueError.
    """
    pass


def test_write_to_db_raises_database_error_on_insert_failure(monkeypatch):
    """
    When insert_weather raises, write_to_db should raise DatabaseError.
    Hint: mock insert_weather to raise an exception.
    """
    pass


def test_weather_dataframe_row_is_converted_correctly(monkeypatch):
    """
    The DataFrame row should be converted to a Weather object with correct types:
    - temperatures are ints
    - sunrise/sunset are datetimes
    - daylight_duration is in hours (int)
    - snowfall_sum and rain_sum are ints
    """
    pass
