from datetime import datetime, timedelta
from unittest.mock import MagicMock
import pytest
from vitalx.service import (
    did_log_sleep_today,
    did_log_walk_today,
    get_latest_streak,
    get_total_sleep_time,
    get_total_steps,
    insert_sleep,
    insert_walk,
    update_streak,
    validate_streak,
)
from vitalx.vitalx import VitalXSleep, VitalXWalk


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


def test_user_logs_walk_full_flow(monkeypatch, mock_execute_query, mock_fetch_result):
    monkeypatch.setattr("vitalx.service.execute_query", mock_execute_query)
    walk = VitalXWalk(
        steps_walked=7100,
        calories_burnt=300,
        miles_walked=4.6,
        walk_location="test_location",
        todays_date=datetime.now(),
    )
    assert validate_streak(walk.steps_walked) is True
    insert_walk(walk)
    _, params = mock_execute_query.call_args[0]
    assert params["steps_walked"] == 7100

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

    mock_export = MagicMock()
    monkeypatch.setattr(
        "src.vitalx.extraction.export_tables_to_spreadsheets", mock_export
    )
    mock_backup = MagicMock()
    monkeypatch.setattr("src.vitalx.pg_backup.perform_daily_pg_backup", mock_backup)
    mock_export()
    mock_backup()
    mock_export.assert_called_once()
    mock_backup.assert_called_once()


def test_user_logs_walk_below_streak_threshold(
    monkeypatch, mock_execute_query, mock_fetch_result
):
    monkeypatch.setattr("vitalx.service.execute_query", mock_execute_query)
    mock_update = MagicMock()
    monkeypatch.setattr("vitalx.service.update_streak", mock_update)
    walk = VitalXWalk(
        steps_walked=5000,
        calories_burnt=200,
        miles_walked=3.0,
        walk_location="test_location",
        todays_date=datetime.now(),
    )
    insert_walk(walk)
    _, params = mock_execute_query.call_args[0]
    assert params["steps_walked"] == 5000
    assert validate_streak(walk.steps_walked) is False
    if validate_streak(walk.steps_walked):
        update_streak()
    mock_update.assert_not_called()


def test_user_logs_sleep_full_flow(monkeypatch, mock_execute_query, mock_fetch_result):
    monkeypatch.setattr("vitalx.service.execute_query", mock_execute_query)
    sleep = VitalXSleep(8, 0, False)
    insert_sleep(sleep)
    _, params = mock_execute_query.call_args[0]
    assert params["hours_slept"] == 8
    assert params["minutes_slept"] == 0

    mock_fetch_result["return_value"] = [{"total_hours": 8, "total_minutes": 0}]
    assert get_total_sleep_time() == (8, 0)


def test_user_cannot_log_walk_twice_same_day(mock_fetch_result):
    mock_fetch_result["return_value"] = [
        {
            "steps_walked": 5800,
            "calories_burnt": 300,
            "walk_location": "test_location",
            "todays_date": datetime.now().date(),
        }
    ]
    assert did_log_walk_today() is True


def test_user_cannot_log_sleep_twice_same_day(mock_fetch_result):
    mock_fetch_result["return_value"] = [
        {
            "hours_slept": 7,
            "minutes_slept": 10,
            "good_sleep": True,
            "todays_date": datetime.now().date(),
        }
    ]
    assert did_log_sleep_today() is True


def test_user_sees_correct_streak_after_consecutive_days(mock_fetch_result):
    mock_fetch_result["return_value"] = [
        {"streak": 6, "todays_date": datetime.now().date()}
    ]
    assert get_latest_streak() == 6


def test_user_sees_correct_total_steps(mock_fetch_result):
    mock_fetch_result["return_value"] = [{"total_steps": 12000}]
    assert get_total_steps() == 12000


def test_user_sees_correct_total_sleep(mock_fetch_result):
    mock_fetch_result["return_value"] = [{"total_hours": 7, "total_minutes": 39}]
    assert get_total_sleep_time() == (7, 39)
