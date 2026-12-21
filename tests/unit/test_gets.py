from vitalx.service import (
    get_total_steps,
    get_total_sleep_time,
    get_walk_history,
    get_last_walk_date,
    get_latest_streak_entry,
    get_total_calories_burnt,
    get_total_miles_walked,
    get_latest_streak,
    get_sleep_history,
    get_total_days,
    get_todays_steps,
    did_log_walk_today,
    get_last_seven_days_walk_data,
    streak_row_exists_for_today,
    update_streak,
    did_log_sleep_today,
    main,
)
from vitalx.exceptions import DatabaseError
from datetime import datetime, date
from unittest.mock import patch
import pytest


@pytest.fixture
def mock_fetch(monkeypatch):
    class MockState:
        return_value = []
        last_call = None

    def fake_fetch_result(query, params=None):
        MockState.last_call = (query, params)  # type: ignore
        return MockState.return_value

    monkeypatch.setattr("vitalx.service.fetch_result", fake_fetch_result)
    return MockState


def test_get_total_steps(mock_fetch):
    mock_fetch.return_value = [{"total_steps": 4875}]
    result = get_total_steps()
    assert result == 4875


def test_fail_get_total_steps(mock_fetch):
    mock_fetch.return_value = []
    with pytest.raises(DatabaseError) as exc_info:
        get_total_steps()
    assert "Failed to retrieve total steps" in str(exc_info.value)


def test_get_total_sleep(mock_fetch):
    mock_fetch.return_value = [{"total_hours": 7, "total_minutes": 39}]
    result = get_total_sleep_time()
    assert result == (7, 39)


def test_fail_get_total_sleep(mock_fetch):
    mock_fetch.return_value = ()
    with pytest.raises(DatabaseError) as exc_info:
        get_total_sleep_time()
    assert "Failed to get total sleep time" in str(exc_info.value)


def test_get_total_days(mock_fetch):
    mock_fetch.return_value = [{"total_days": 43}]
    result = get_total_days()
    assert result == 43


def test_fail_get_total_days(mock_fetch):
    mock_fetch.return_value = []
    with pytest.raises(DatabaseError) as exc_info:
        get_total_days()
    assert "Failed to get total days" in str(exc_info.value)


def test_get_total_calories_burnt(mock_fetch):
    mock_fetch.return_value = [{"total_calories_burnt": 327}]
    result = get_total_calories_burnt()
    assert result == 327


def test_fail_get_total_calories_burnt(mock_fetch):
    mock_fetch.return_value = []
    with pytest.raises(DatabaseError) as exc_info:
        get_total_calories_burnt()
    assert "Failed to get total calories burnt" in str(exc_info.value)


def test_get_total_miles_walked(mock_fetch):
    mock_fetch.return_value = [{"total_miles_walked": 6.1}]
    result = get_total_miles_walked()
    assert result == "6.1"


def test_fail_get_total_miles_walked(mock_fetch):
    mock_fetch.return_value = []
    with pytest.raises(DatabaseError) as exc_info:
        get_total_miles_walked()
    assert "Failed to get total miles walked" in str(exc_info.value)


def test_get_walk_history(mock_fetch):
    mock_fetch.return_value = [
        {
            "steps_walked": 6100,
            "calories_burnt": 304,
            "walk_location": "test_location",
            "todays_date": datetime.now(),
        }
    ]
    result = get_walk_history()
    assert result[0]["steps_walked"] == 6100
    assert result[0]["calories_burnt"] == 304
    assert result[0]["walk_location"] == "test_location"


def test_fail_get_walk_history(mock_fetch):
    mock_fetch.return_value = []
    result = get_walk_history()
    assert result == []


def test_get_last_walk_date(mock_fetch):
    mock_fetch.return_value = [{"todays_date": datetime.now().date()}]
    result = get_last_walk_date()
    assert result == datetime.now().date()


def test_fail_get_last_walk_date(mock_fetch):
    mock_fetch.return_value = []
    with pytest.raises(DatabaseError) as exc_info:
        get_last_walk_date()
    assert "Failed to get last walk date" in str(exc_info.value)


def test_get_sleep_history(mock_fetch):
    mock_fetch.return_value = [
        {
            "hours_slept": 8,
            "minutes_slept": 32,
            "good_sleep": True,
            "todays_date": datetime.now().date(),
        }
    ]
    result = get_sleep_history()
    assert isinstance(result, list)
    assert len(result) > 0


def test_fail_get_sleep_history(mock_fetch):
    mock_fetch.return_value = []
    result = get_sleep_history()
    assert result == []


def test_get_latest_streak_entry(mock_fetch):
    mock_fetch.return_value = [{"streak": 23, "todays_date": datetime.now().date()}]
    result = get_latest_streak_entry()
    assert result == (23, datetime.now().date())


def test_fail_get_latest_streak_entry(mock_fetch):
    mock_fetch.return_value = []
    with pytest.raises(DatabaseError) as exc_info:
        get_latest_streak_entry()
    assert "Failed to get latest streak due to" in str(exc_info.value)


def test_get_latest_streak(mock_fetch):
    mock_fetch.return_value = [{"streak": 23, "todays_date": datetime.now().date()}]
    result = get_latest_streak()
    assert result == 23


def test_get_walk_history_fetch_raises():
    with patch("vitalx.service.fetch_result", side_effect=Exception("db down")):
        with pytest.raises(DatabaseError) as exc_info:
            get_walk_history()
    assert "Failed to get walk history due to" in str(exc_info.value)


def test_get_last_walk_date_datetime_branch():
    with patch(
        "vitalx.service.fetch_result",
        return_value=[{"todays_date": datetime.now()}],
    ):
        result = get_last_walk_date()
    assert isinstance(result, date)


def test_get_todays_steps_success():
    with patch("vitalx.service.fetch_result", return_value=[{"steps_walked": 4200}]):
        result = get_todays_steps()
    assert result == 4200


def test_get_todays_steps_db_error():
    with patch("vitalx.service.fetch_result", side_effect=Exception("db down")):
        with pytest.raises(DatabaseError) as exc_info:
            get_todays_steps()
    assert "Failed to get ltodays step count due to" in str(exc_info.value)


def test_did_log_walk_today_db_error():
    with patch("vitalx.service.fetch_result", side_effect=Exception("db down")):
        with pytest.raises(DatabaseError) as exc_info:
            did_log_walk_today()
    assert "Failed to check daily walk status due to" in str(exc_info.value)


def test_get_last_seven_days_walk_data_db_error():
    with patch("vitalx.service.fetch_result", side_effect=Exception("db down")):
        with pytest.raises(DatabaseError) as exc_info:
            get_last_seven_days_walk_data()
    assert "Failed to retrieve walk data for the last 7 days due to" in str(
        exc_info.value
    )


def test_get_last_seven_days_walk_data_passes_days(mock_fetch):
    mock_fetch.return_value = [{"steps_walked": 7000}]
    result = get_last_seven_days_walk_data(days=14)
    assert result == [{"steps_walked": 7000}]
    assert mock_fetch.last_call[1] == {"days": 14}


def test_get_last_seven_days_walk_data_default_days(mock_fetch):
    mock_fetch.return_value = [{"steps_walked": 7000}]
    result = get_last_seven_days_walk_data()
    assert result == [{"steps_walked": 7000}]
    assert mock_fetch.last_call[1] == {"days": 7}


def test_streak_row_exists_for_today_db_error():
    with patch("vitalx.service.fetch_result", side_effect=Exception("db down")):
        with pytest.raises(DatabaseError) as exc_info:
            streak_row_exists_for_today()
    assert "Failed to confirm if streak row exists for today due to" in str(
        exc_info.value
    )


def test_update_streak_none_entry():
    today = datetime.now().date()
    with (
        patch("vitalx.service.get_last_walk_date", return_value=today),
        patch("vitalx.service.streak_row_exists_for_today", return_value=False),
        patch("vitalx.service.get_latest_streak_entry", return_value=None),
        patch("vitalx.service.execute_query"),
    ):
        update_streak()  # noqa


def test_update_streak_db_error():
    today = datetime.now().date()
    with (
        patch("vitalx.service.get_last_walk_date", return_value=today),
        patch("vitalx.service.streak_row_exists_for_today", return_value=False),
        patch("vitalx.service.get_latest_streak_entry", return_value=None),
        patch("vitalx.service.execute_query", side_effect=Exception("db down")),
    ):
        with pytest.raises(DatabaseError) as exc_info:
            update_streak()
    assert "Failed to update streak due to" in str(exc_info.value)


def test_get_sleep_history_db_error():
    with patch("vitalx.service.fetch_result", side_effect=Exception("db down")):
        with pytest.raises(DatabaseError) as exc_info:
            get_sleep_history()
    assert "Failed to retrieve sleep history due to" in str(exc_info.value)


def test_did_log_sleep_today_db_error():
    with patch("vitalx.service.fetch_result", side_effect=Exception("db down")):
        with pytest.raises(DatabaseError) as exc_info:
            did_log_sleep_today()
    assert "Failed to check daily sleep status due to" in str(exc_info.value)


def test_main_runs():
    with patch("vitalx.service.get_last_seven_days_walk_data", return_value=[]):
        main()  # noqa


@patch("vitalx.service.get_latest_streak_entry")
def test_fail_get_latest_streak(mock_get_streak_entry):
    mock_get_streak_entry.return_value = []
    result = get_latest_streak()
    assert result == 1
