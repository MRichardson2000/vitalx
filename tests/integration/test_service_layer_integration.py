from datetime import datetime, timedelta
from unittest.mock import MagicMock
import pytest
from vitalx.service import (
    get_latest_streak,
    get_sleep_history,
    get_total_sleep_time,
    get_walk_history,
    insert_sleep,
    insert_walk,
    insert_weather,
    update_streak,
    validate_streak,
)
from vitalx.exceptions import DatabaseError, ValidationError
from vitalx.vitalx import VitalXSleep, VitalXWalk, Weather


SAMPLE_WALK = VitalXWalk(
    steps_walked=7500,
    calories_burnt=350,
    miles_walked=5.2,
    walk_location="test_location",
    todays_date=datetime.now(),
)

SAMPLE_SLEEP = VitalXSleep(
    hours_slept=8,
    minutes_slept=30,
    good_sleep=True,
    todays_date=datetime.now(),
)

SAMPLE_WEATHER = Weather(
    temperature_2m_min=10,
    temperature_2m_max=20,
    sunrise=datetime(2026, 8, 28, 4, 57, 0),
    sunset=datetime(2026, 8, 28, 19, 34, 0),
    daylight_duration=53820,
    snowfall_sum=0,
    rain_sum=0,
    todays_date=datetime.now(),
)


@pytest.fixture
def mock_execute_query(monkeypatch):
    return MagicMock()


@pytest.fixture
def mock_fetch_result(monkeypatch):
    state = {"return_value": []}

    def fake_fetch_result(query):
        return state["return_value"]

    monkeypatch.setattr("vitalx.service.fetch_result", fake_fetch_result)
    return state


def test_insert_walk_then_get_walk_history_returns_it(
    monkeypatch, mock_execute_query, mock_fetch_result
):
    monkeypatch.setattr("vitalx.service.execute_query", mock_execute_query)
    insert_walk(SAMPLE_WALK)
    mock_execute_query.assert_called_once()
    _, params = mock_execute_query.call_args[0]
    assert params["steps_walked"] == SAMPLE_WALK.steps_walked
    assert params["walk_location"] == SAMPLE_WALK.walk_location

    mock_fetch_result["return_value"] = [
        {
            "steps_walked": SAMPLE_WALK.steps_walked,
            "calories_burnt": SAMPLE_WALK.calories_burnt,
            "miles_walked": SAMPLE_WALK.miles_walked,
            "walk_location": SAMPLE_WALK.walk_location,
            "todays_date": SAMPLE_WALK.todays_date,
        }
    ]
    history = get_walk_history()
    assert len(history) == 1
    assert history[0]["steps_walked"] == SAMPLE_WALK.steps_walked
    assert history[0]["walk_location"] == SAMPLE_WALK.walk_location


def test_insert_sleep_then_get_sleep_history_returns_it(
    monkeypatch, mock_execute_query, mock_fetch_result
):
    monkeypatch.setattr("vitalx.service.execute_query", mock_execute_query)
    insert_sleep(SAMPLE_SLEEP)
    mock_execute_query.assert_called_once()
    _, params = mock_execute_query.call_args[0]
    assert params["hours_slept"] == SAMPLE_SLEEP.hours_slept
    assert params["minutes_slept"] == SAMPLE_SLEEP.minutes_slept
    assert params["good_sleep"] == SAMPLE_SLEEP.good_sleep

    mock_fetch_result["return_value"] = [
        {
            "hours_slept": SAMPLE_SLEEP.hours_slept,
            "minutes_slept": SAMPLE_SLEEP.minutes_slept,
            "good_sleep": SAMPLE_SLEEP.good_sleep,
            "todays_date": SAMPLE_SLEEP.todays_date,
        }
    ]
    history = get_sleep_history()
    assert len(history) == 1
    assert history[0]["hours_slept"] == SAMPLE_SLEEP.hours_slept


def test_insert_weather_then_get_weather_returns_it(monkeypatch, mock_execute_query):
    monkeypatch.setattr("vitalx.service.execute_query", mock_execute_query)
    insert_weather(SAMPLE_WEATHER)
    mock_execute_query.assert_called_once()
    _, params = mock_execute_query.call_args[0]
    assert params["temperature_2m_min"] == SAMPLE_WEATHER.temperature_2m_min
    assert params["temperature_2m_max"] == SAMPLE_WEATHER.temperature_2m_max
    assert params["todays_date"] == SAMPLE_WEATHER.todays_date


def test_update_streak_increments_on_consecutive_days(monkeypatch, mock_execute_query):
    monkeypatch.setattr("vitalx.service.execute_query", mock_execute_query)
    today = datetime.now().date()
    yesterday = today - timedelta(days=1)
    monkeypatch.setattr("vitalx.service.get_last_walk_date", lambda: today)
    monkeypatch.setattr("vitalx.service.streak_row_exists_for_today", lambda: False)
    monkeypatch.setattr(
        "vitalx.service.get_latest_streak_entry", lambda: (5, yesterday)
    )
    update_streak()
    _, params = mock_execute_query.call_args[0]
    assert params["streak"] == 6


def test_update_streak_resets_when_gap_in_days(monkeypatch, mock_execute_query):
    monkeypatch.setattr("vitalx.service.execute_query", mock_execute_query)
    today = datetime.now().date()
    two_days_ago = today - timedelta(days=2)
    monkeypatch.setattr("vitalx.service.get_last_walk_date", lambda: today)
    monkeypatch.setattr("vitalx.service.streak_row_exists_for_today", lambda: False)
    monkeypatch.setattr(
        "vitalx.service.get_latest_streak_entry", lambda: (5, two_days_ago)
    )
    update_streak()
    _, params = mock_execute_query.call_args[0]
    assert params["streak"] == 1


def test_update_streak_no_op_when_streak_exists_today(monkeypatch, mock_execute_query):
    monkeypatch.setattr("vitalx.service.execute_query", mock_execute_query)
    monkeypatch.setattr(
        "vitalx.service.get_last_walk_date", lambda: datetime.now().date()
    )
    monkeypatch.setattr("vitalx.service.streak_row_exists_for_today", lambda: True)
    update_streak()
    mock_execute_query.assert_not_called()


def test_update_streak_no_op_when_no_walk_today(monkeypatch, mock_execute_query):
    monkeypatch.setattr("vitalx.service.execute_query", mock_execute_query)
    yesterday = datetime.now().date() - timedelta(days=1)
    monkeypatch.setattr("vitalx.service.get_last_walk_date", lambda: yesterday)
    update_streak()
    mock_execute_query.assert_not_called()


def test_get_latest_streak_returns_streak_value(monkeypatch):
    monkeypatch.setattr(
        "vitalx.service.get_latest_streak_entry", lambda: (10, datetime.now().date())
    )
    assert get_latest_streak() == 10


def test_get_latest_streak_returns_one_when_no_entries(monkeypatch):
    monkeypatch.setattr("vitalx.service.get_latest_streak_entry", lambda: None)
    assert get_latest_streak() == 1


def test_validate_streak_above_threshold_returns_true():
    assert validate_streak(steps_walked=7000, required_steps=6000) is True


def test_validate_streak_below_threshold_returns_false():
    assert validate_streak(steps_walked=5000, required_steps=6000) is False


def test_validate_streak_exactly_threshold_returns_true():
    assert validate_streak(steps_walked=6000, required_steps=6000) is True


def test_full_walk_flow_integration(monkeypatch, mock_execute_query, mock_fetch_result):
    monkeypatch.setattr("vitalx.service.execute_query", mock_execute_query)
    today = datetime.now().date()
    yesterday = today - timedelta(days=1)
    assert validate_streak(SAMPLE_WALK.steps_walked) is True
    insert_walk(SAMPLE_WALK)
    _, params = mock_execute_query.call_args[0]
    assert params["steps_walked"] == SAMPLE_WALK.steps_walked
    monkeypatch.setattr("vitalx.service.get_last_walk_date", lambda: today)
    monkeypatch.setattr("vitalx.service.streak_row_exists_for_today", lambda: False)
    monkeypatch.setattr(
        "vitalx.service.get_latest_streak_entry", lambda: (5, yesterday)
    )
    update_streak()
    _, params = mock_execute_query.call_args[0]
    assert params["streak"] == 6
    monkeypatch.setattr("vitalx.service.get_latest_streak_entry", lambda: (6, today))
    assert get_latest_streak() == 6


def test_full_sleep_flow_integration(
    monkeypatch, mock_execute_query, mock_fetch_result
):
    monkeypatch.setattr("vitalx.service.execute_query", mock_execute_query)
    insert_sleep(SAMPLE_SLEEP)
    _, params = mock_execute_query.call_args[0]
    assert params["hours_slept"] == SAMPLE_SLEEP.hours_slept
    assert params["minutes_slept"] == SAMPLE_SLEEP.minutes_slept
    mock_fetch_result["return_value"] = [{"total_hours": 8, "total_minutes": 30}]
    assert get_total_sleep_time() == (8, 30)


def test_insert_walk_validation_error_propagates():
    bad_walk = VitalXWalk(
        steps_walked=0,
        calories_burnt=100,
        miles_walked=1.0,
        walk_location="test",
    )
    with pytest.raises(ValidationError):
        insert_walk(bad_walk)


def test_insert_walk_database_error_propagates(monkeypatch):
    monkeypatch.setattr(
        "vitalx.service.execute_query",
        MagicMock(side_effect=Exception("connection lost")),
    )
    with pytest.raises(DatabaseError):
        insert_walk(SAMPLE_WALK)
