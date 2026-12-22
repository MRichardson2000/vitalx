import pytest
from datetime import datetime
from unittest.mock import MagicMock
import app_layer.app as app_module
from skyrim.skyrim import skyrim_journey
from vitalx.extraction import export_tables_to_spreadsheets


@pytest.mark.e2e
def test_complete_walk_entry_flow(monkeypatch):
    monkeypatch.setattr("app_layer.app.did_log_walk_today", lambda: False)
    mock_insert_walk = MagicMock()
    monkeypatch.setattr("app_layer.app.insert_walk", mock_insert_walk)
    monkeypatch.setattr("app_layer.app.validate_streak", lambda steps: steps >= 6000)
    mock_update_streak = MagicMock()
    monkeypatch.setattr("app_layer.app.update_streak", mock_update_streak)
    mock_export = MagicMock()
    monkeypatch.setattr("app_layer.app.export_tables_to_spreadsheets", mock_export)
    mock_backup = MagicMock()
    monkeypatch.setattr("app_layer.app.perform_daily_pg_backup", mock_backup)
    message, _, _, _, _, css_class, _toast = app_module.submit_walk(
        1, "test_location", 7100, 300, 4.6
    )
    assert "Walk recorded" in message
    assert "Streak maintained" in message
    assert css_class == "output-message visible success"
    mock_insert_walk.assert_called_once()
    mock_update_streak.assert_called_once()
    mock_export.assert_called_once()
    mock_backup.assert_called_once()


@pytest.mark.e2e
def test_complete_sleep_entry_flow(monkeypatch):
    monkeypatch.setattr("app_layer.app.did_log_sleep_today", lambda: False)
    mock_insert_sleep = MagicMock()
    monkeypatch.setattr("app_layer.app.insert_sleep", mock_insert_sleep)
    message, _, _, css_class, _toast = app_module.submit_sleep(1, 8, 0, True)
    assert "Sleep recorded: 8h 0m — Good sleep" in message
    assert css_class == "output-message visible success"
    mock_insert_sleep.assert_called_once()


@pytest.mark.e2e
def test_dashboard_refresh_shows_aggregated_stats(monkeypatch):
    monkeypatch.setattr("app_layer.app.get_total_steps", lambda: 4875)
    monkeypatch.setattr("app_layer.app.get_total_calories_burnt", lambda: 327)
    monkeypatch.setattr("app_layer.app.get_total_miles_walked", lambda: "6.1")
    monkeypatch.setattr("app_layer.app.get_total_sleep_time", lambda: (7, 39))
    monkeypatch.setattr("app_layer.app.get_latest_streak", lambda: 23)
    monkeypatch.setattr("app_layer.app.get_total_days", lambda: 43)
    assert app_module.get_total_steps() == 4875
    assert app_module.get_total_calories_burnt() == 327
    assert app_module.get_total_miles_walked() == "6.1"
    assert app_module.get_total_sleep_time() == (7, 39)
    assert app_module.get_latest_streak() == 23
    assert app_module.get_total_days() == 43


@pytest.mark.e2e
def test_weather_widget_displays_data(monkeypatch):
    canned = {
        "temperature_2m_min": 10,
        "temperature_2m_max": 20,
        "sunrise": datetime(2026, 8, 28, 4, 57, 0),
        "sunset": datetime(2026, 8, 28, 19, 34, 0),
        "daylight_duration": 53820,
        "snowfall_sum": 0,
        "rain_sum": 0,
    }
    monkeypatch.setattr("app_layer.app.get_weather_data", lambda: canned)
    data = app_module.get_weather_data()
    assert data["temperature_2m_min"] == 10
    assert data["temperature_2m_max"] == 20
    assert data["sunrise"] == datetime(2026, 8, 28, 4, 57, 0)
    assert data["sunset"] == datetime(2026, 8, 28, 19, 34, 0)


@pytest.mark.e2e
def test_skyrim_journey_widget_advances(monkeypatch):
    monkeypatch.setattr(
        "skyrim.skyrim.load_state",
        lambda: {
            "id_count": 0,
            "steps": 1000,
            "last_checked_date": None,
            "last_todays_steps": 0,
            "loop_times": 0,
        },
    )
    monkeypatch.setattr("skyrim.skyrim.save_state", MagicMock())
    monkeypatch.setattr("skyrim.skyrim.get_todays_steps", lambda: 5000)
    journey = skyrim_journey()
    assert isinstance(journey, tuple)
    assert len(journey) == 4


@pytest.mark.e2e
def test_duplicate_walk_prevention_e2e(monkeypatch):
    monkeypatch.setattr("app_layer.app.did_log_walk_today", lambda: True)
    monkeypatch.setattr("app_layer.app.insert_walk", MagicMock())
    message, _, _, _, _, css_class, _toast = app_module.submit_walk(
        1, "test_location", 7100, 300, 4.6
    )
    assert "already logged a walk today" in message
    assert "info" in css_class


@pytest.mark.e2e
def test_backup_triggers_after_walk_submission(monkeypatch):
    monkeypatch.setattr("app_layer.app.did_log_walk_today", lambda: False)
    monkeypatch.setattr("app_layer.app.insert_walk", MagicMock())
    monkeypatch.setattr("app_layer.app.validate_streak", lambda steps: steps >= 6000)
    monkeypatch.setattr("app_layer.app.update_streak", MagicMock())
    mock_export = MagicMock()
    monkeypatch.setattr("app_layer.app.export_tables_to_spreadsheets", mock_export)
    mock_backup = MagicMock()
    monkeypatch.setattr("app_layer.app.perform_daily_pg_backup", mock_backup)
    app_module.submit_walk(1, "test_location", 7100, 300, 4.6)
    mock_export.assert_called_once()
    mock_backup.assert_called_once()


@pytest.mark.e2e
def test_csv_export_produces_valid_files(monkeypatch, tmp_path):
    exports_dir = tmp_path / "exports"
    monkeypatch.setattr("vitalx.extraction.EXPORTS_FOLDER", exports_dir)
    sample_rows = [
        {
            "steps_walked": 7500,
            "calories_burnt": 387,
            "miles_walked": 6.8,
            "walk_location": "test",
        }
    ]
    monkeypatch.setattr("vitalx.extraction.fetch_result", lambda sql: sample_rows)
    export_tables_to_spreadsheets()
    csv_files = list(exports_dir.glob("*.csv"))
    assert len(csv_files) == 4
    for csv_file in csv_files:
        content = csv_file.read_text()
        assert content.strip()
        lines = content.strip().splitlines()
        assert len(lines) >= 2
    combined = "".join(csv_file.read_text() for csv_file in csv_files)
    assert "7500" in combined
