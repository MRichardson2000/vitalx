"""Front-end tests for VitalX Gothic Dashboard (app_layer/)."""

import sys
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).parent.parent.parent)
)  # project root: makes app_layer importable

import pandas as pd
from unittest.mock import patch
from datetime import datetime, timedelta

from app_layer.app import (
    weekly_steps_chart,
    monthly_sleep_chart,
    sleep_quality_pie,
    location_pie,
    stat_card,
    status_card,
    create_layout,
    submit_walk,
    submit_sleep,
    toggle_sleep_quality,
    refresh_stats,
    update_history,
    update_date,
    update_quote,
    update_weather,
    update_skyrim,
    update_weekly_chart,
    update_monthly_chart,
    update_sleep_pie,
    update_location_pie,
)
from vitalx.exceptions import ValidationError, DatabaseError


class TestStatCard:
    def test_stat_card_returns_div(self):
        card = stat_card("👟", "Total Steps", "10,000", "", "crimson")
        assert card is not None
        assert card.className == "stat-card crimson"  # type: ignore


class TestStatusCard:
    def test_status_card_returns_div(self):
        card = status_card("Walk", "Logged Today", "logged", "7,500 steps", "")
        assert card is not None
        assert card.className == "status-card logged"  # type: ignore


class TestCharts:
    def test_weekly_steps_chart_returns_figure(self):
        fig = weekly_steps_chart()
        assert fig is not None
        assert hasattr(fig, "data")

    def test_monthly_sleep_chart_returns_figure(self):
        fig = monthly_sleep_chart()
        assert fig is not None
        assert hasattr(fig, "data")

    def test_sleep_quality_pie_returns_figure(self):
        fig = sleep_quality_pie()
        assert fig is not None
        assert hasattr(fig, "data")

    def test_location_pie_returns_figure(self):
        fig = location_pie()
        assert fig is not None
        assert hasattr(fig, "data")


class TestLayout:
    def test_create_layout_returns_div(self):
        layout = create_layout()
        assert layout is not None
        assert layout.className == "container"  # type: ignore


class TestWalkHistoryMock:
    """Test chart functions with mocked walk history data."""

    @patch("app_layer.app.get_walk_history")
    def test_weekly_steps_chart_with_data(self, mock_history):
        mock_history.return_value = [
            {
                "todays_date": datetime.now(),
                "steps_walked": 7500,
                "walk_location": "Park",
            },
            {
                "todays_date": datetime.now(),
                "steps_walked": 8200,
                "walk_location": "Mall",
            },
        ]
        fig = weekly_steps_chart()
        assert fig is not None

    @patch("app_layer.app.get_walk_history")
    def test_location_pie_with_data(self, mock_history):
        mock_history.return_value = [
            {
                "todays_date": datetime.now(),
                "steps_walked": 7500,
                "walk_location": "Park",
            },
            {
                "todays_date": datetime.now(),
                "steps_walked": 8200,
                "walk_location": "Park",
            },
            {
                "todays_date": datetime.now(),
                "steps_walked": 5000,
                "walk_location": "High Street",
            },
        ]
        fig = location_pie()
        assert fig is not None


class TestSleepHistoryMock:
    """Test chart functions with mocked sleep history data."""

    @patch("app_layer.app.get_sleep_history")
    def test_monthly_sleep_chart_with_data(self, mock_history):
        mock_history.return_value = [
            {
                "todays_date": datetime.now(),
                "hours_slept": 8,
                "minutes_slept": 0,
                "good_sleep": True,
            },
            {
                "todays_date": datetime.now(),
                "hours_slept": 6,
                "minutes_slept": 30,
                "good_sleep": False,
            },
        ]
        fig = monthly_sleep_chart()
        assert fig is not None

    @patch("app_layer.app.get_sleep_history")
    def test_sleep_quality_pie_with_data(self, mock_history):
        mock_history.return_value = [
            {
                "todays_date": datetime.now(),
                "hours_slept": 8,
                "minutes_slept": 0,
                "good_sleep": True,
            },
            {
                "todays_date": datetime.now(),
                "hours_slept": 6,
                "minutes_slept": 30,
                "good_sleep": False,
            },
            {
                "todays_date": datetime.now(),
                "hours_slept": 7,
                "minutes_slept": 0,
                "good_sleep": True,
            },
        ]
        fig = sleep_quality_pie()
        assert fig is not None


class TestSubmitWalk:
    """Test walk submission callback behaviour, including error handling."""

    @patch("app_layer.app.did_log_walk_today", return_value=False)
    @patch("app_layer.app.insert_walk")
    @patch("app_layer.app.validate_walk")
    @patch("app_layer.app.validate_streak", return_value=True)
    @patch("app_layer.app.update_streak")
    @patch("app_layer.app.export_tables_to_spreadsheets")
    @patch("app_layer.app.perform_daily_pg_backup")
    def test_submit_walk_success_streak_maintained(
        self,
        mock_backup,
        mock_export,
        mock_update_streak,
        mock_validate_streak,
        mock_validate_walk,
        mock_insert_walk,
        mock_did_log,
    ):
        msg, *_ignored, cls = submit_walk(1, "Park", "7500", "300", "4.2")
        assert "Walk recorded! Streak maintained" in msg
        assert cls == "output-message visible success"
        mock_insert_walk.assert_called_once()
        mock_update_streak.assert_called_once()

    @patch("app_layer.app.did_log_walk_today", return_value=False)
    @patch("app_layer.app.insert_walk")
    @patch("app_layer.app.validate_walk")
    @patch("app_layer.app.validate_streak", return_value=False)
    @patch("app_layer.app.update_streak")
    @patch("app_layer.app.export_tables_to_spreadsheets")
    @patch("app_layer.app.perform_daily_pg_backup")
    def test_submit_walk_success_streak_broken(
        self,
        mock_backup,
        mock_export,
        mock_update_streak,
        mock_validate_streak,
        mock_validate_walk,
        mock_insert_walk,
        mock_did_log,
    ):
        msg, *_ignored, cls = submit_walk(1, "Park", "100", "300", "4.2")
        assert "below streak threshold" in msg
        assert cls == "output-message visible success"
        mock_update_streak.assert_not_called()

    @patch("app_layer.app.did_log_walk_today", return_value=True)
    def test_submit_walk_duplicate_today(self, mock_did_log):
        msg, *_ignored, cls = submit_walk(1, "Park", "7500", "300", "4.2")
        assert "already logged" in msg
        assert cls == "output-message visible info"

    @patch("app_layer.app.did_log_walk_today", return_value=False)
    def test_submit_walk_invalid_steps_type_error(self, mock_did_log):
        msg, *_ignored, cls = submit_walk(1, "Park", "not-a-number", "300", "4.2")
        assert "Invalid input" in msg
        assert cls == "output-message visible error"

    @patch("app_layer.app.did_log_walk_today", return_value=False)
    def test_submit_walk_missing_values(self, mock_did_log):
        msg, *_ignored, cls = submit_walk(1, None, None, None, None)
        assert "Invalid input" in msg
        assert cls == "output-message visible error"

    @patch("app_layer.app.did_log_walk_today", return_value=False)
    def test_submit_walk_blank_location(self, mock_did_log):
        msg, *_ignored, cls = submit_walk(1, "   ", "7500", "300", "4.2")
        assert "Invalid input" in msg
        assert cls == "output-message visible error"

    @patch("app_layer.app.did_log_walk_today", return_value=False)
    @patch(
        "app_layer.app.validate_walk",
        side_effect=ValidationError("Steps walked must be greater than 0"),
    )
    def test_submit_walk_validation_error(self, mock_validate_walk, mock_did_log):
        msg, *_ignored, cls = submit_walk(1, "Park", "0", "300", "4.2")
        assert "Invalid input" in msg
        assert cls == "output-message visible error"

    @patch("app_layer.app.did_log_walk_today", return_value=False)
    @patch("app_layer.app.insert_walk", side_effect=DatabaseError("connection lost"))
    def test_submit_walk_database_error(self, mock_insert_walk, mock_did_log):
        msg, *_ignored, cls = submit_walk(1, "Park", "7500", "300", "4.2")
        assert "Failed to save walk" in msg
        assert cls == "output-message visible error"

    def test_submit_walk_no_clicks(self):
        msg, *_ignored, cls = submit_walk(0, "Park", "7500", "300", "4.2")
        assert msg == ""
        assert cls == "output-message"


class TestSubmitSleep:
    """Test sleep submission callback behaviour, including error handling."""

    @patch("app_layer.app.did_log_sleep_today", return_value=False)
    @patch("app_layer.app.insert_sleep")
    @patch("app_layer.app.validate_sleep")
    def test_submit_sleep_success_good(
        self, mock_validate_sleep, mock_insert_sleep, mock_did_log
    ):
        msg, *_ignored, cls = submit_sleep(1, "8", "0", True)
        assert "Sleep recorded: 8h 0m — Good sleep" in msg
        assert cls == "output-message visible success"

    @patch("app_layer.app.did_log_sleep_today", return_value=False)
    @patch("app_layer.app.insert_sleep")
    @patch("app_layer.app.validate_sleep")
    def test_submit_sleep_success_bad(
        self, mock_validate_sleep, mock_insert_sleep, mock_did_log
    ):
        msg, *_ignored, cls = submit_sleep(1, "6", "30", False)
        assert "Bad sleep" in msg
        assert cls == "output-message visible success"

    @patch("app_layer.app.did_log_sleep_today", return_value=True)
    def test_submit_sleep_duplicate_today(self, mock_did_log):
        msg, *_ignored, cls = submit_sleep(1, "8", "0", True)
        assert "already logged" in msg
        assert cls == "output-message visible info"

    @patch("app_layer.app.did_log_sleep_today", return_value=False)
    def test_submit_sleep_invalid_hours(self, mock_did_log):
        msg, *_ignored, cls = submit_sleep(1, "not-a-number", "0", True)
        assert "Invalid input" in msg
        assert cls == "output-message visible error"

    @patch("app_layer.app.did_log_sleep_today", return_value=False)
    def test_submit_sleep_missing_values(self, mock_did_log):
        msg, *_ignored, cls = submit_sleep(1, None, None, True)
        assert "Invalid input" in msg
        assert cls == "output-message visible error"

    @patch("app_layer.app.did_log_sleep_today", return_value=False)
    @patch(
        "app_layer.app.validate_sleep",
        side_effect=ValidationError("Hours slept cannot be blank"),
    )
    def test_submit_sleep_validation_error(self, mock_validate_sleep, mock_did_log):
        msg, *_ignored, cls = submit_sleep(1, "0", "0", True)
        assert "Invalid input" in msg
        assert cls == "output-message visible error"

    @patch("app_layer.app.did_log_sleep_today", return_value=False)
    @patch("app_layer.app.insert_sleep", side_effect=DatabaseError("connection lost"))
    def test_submit_sleep_database_error(self, mock_insert_sleep, mock_did_log):
        msg, *_ignored, cls = submit_sleep(1, "8", "0", True)
        assert "Failed to save sleep" in msg
        assert cls == "output-message visible error"

    def test_submit_sleep_no_clicks(self):
        msg, *_ignored, cls = submit_sleep(0, "8", "0", True)
        assert msg == ""
        assert cls == "output-message"


class TestToggleSleepQuality:
    """Test the sleep quality toggle callback."""

    @patch("app_layer.app.callback_context")
    def test_no_trigger_defaults_to_good(self, mock_ctx):
        mock_ctx.triggered = []
        data, good_cls, bad_cls = toggle_sleep_quality(None, None)
        assert data is True
        assert good_cls == "quality-btn active"
        assert bad_cls == "quality-btn"

    @patch("app_layer.app.callback_context")
    def test_bad_button_triggered(self, mock_ctx):
        mock_ctx.triggered = [{"prop_id": "sleep-quality-bad.n_clicks"}]
        data, good_cls, bad_cls = toggle_sleep_quality(0, 1)
        assert data is False
        assert good_cls == "quality-btn"
        assert bad_cls == "quality-btn active bad"

    @patch("app_layer.app.callback_context")
    def test_good_button_triggered(self, mock_ctx):
        mock_ctx.triggered = [{"prop_id": "sleep-quality-good.n_clicks"}]
        data, good_cls, bad_cls = toggle_sleep_quality(1, 0)
        assert data is True
        assert good_cls == "quality-btn active"
        assert bad_cls == "quality-btn"


class TestRefreshStats:
    """Test the refresh_stats callback aggregates service data correctly."""

    @patch("app_layer.app.get_total_steps", return_value=10_000)
    @patch("app_layer.app.get_total_calories_burnt", return_value=500)
    @patch("app_layer.app.get_total_miles_walked", return_value="10.5")
    @patch("app_layer.app.get_total_sleep_time", return_value=(7, 30))
    @patch("app_layer.app.get_latest_streak", return_value=5)
    @patch("app_layer.app.get_total_days", return_value=10)
    @patch("app_layer.app.did_log_walk_today", return_value=True)
    @patch("app_layer.app.did_log_sleep_today", return_value=False)
    @patch("app_layer.app.get_todays_steps", return_value=3_000)
    @patch("app_layer.app.get_walk_history", return_value=[])
    @patch("app_layer.app.did_sleep_eight_hours_last_night", return_value=True)
    def test_refresh_stats_returns_expected_structure(
        self,
        mock_fatigue,
        mock_walk_history,
        mock_todays_steps,
        mock_slept_today,
        mock_walked_today,
        mock_total_days,
        mock_streak,
        mock_sleep_time,
        mock_miles,
        mock_calories,
        mock_steps,
    ):
        stats, status, walk_msg, sleep_msg, walk_cls, sleep_cls = refresh_stats(0)
        assert len(stats) == 6
        assert len(status) == 2
        assert walk_msg == ""
        assert sleep_msg == ""
        assert walk_cls == "output-message"
        assert sleep_cls == "output-message"


class TestUpdateHistory:
    """Test the history table callback."""

    @patch("app_layer.app.get_walk_history")
    @patch("app_layer.app.get_sleep_history")
    def test_update_history_mixes_walk_and_sleep(
        self, mock_sleep_history, mock_walk_history
    ):
        mock_walk_history.return_value = [
            {
                "todays_date": datetime.now(),
                "steps_walked": 7500,
                "walk_location": "Park",
            },
        ]
        mock_sleep_history.return_value = [
            {
                "todays_date": datetime.now(),
                "hours_slept": 8,
                "minutes_slept": 0,
                "good_sleep": True,
            },
        ]
        result = update_history(0)
        assert result is not None

    @patch("app_layer.app.get_walk_history", return_value=[])
    @patch("app_layer.app.get_sleep_history", return_value=[])
    def test_update_history_empty(self, mock_sleep_history, mock_walk_history):
        result = update_history(0)
        assert result is not None

    @patch("app_layer.app.get_walk_history", side_effect=Exception("db down"))
    @patch("app_layer.app.get_sleep_history", return_value=[])
    def test_update_history_database_error(self, mock_sleep_history, mock_walk_history):
        result = update_history(0)
        assert result is not None


class TestSimpleCallbacks:
    """Test the lightweight date and quote callbacks."""

    def test_update_date(self):
        result = update_date(0)
        assert result == datetime.now().strftime("%A, %d %B %Y")

    def test_update_quote(self):
        result = update_quote(0)
        assert result.startswith('"')
        assert result.endswith('"')


class TestChartEdgeCases:
    """Test chart helpers with incomplete or unusual data."""

    @patch("app_layer.app.get_sleep_history")
    def test_monthly_sleep_chart_missing_minutes_column(self, mock_sleep_history):
        """Sleep rows without a minutes_slept column must not break the chart."""
        mock_sleep_history.return_value = [
            {"todays_date": datetime.now(), "hours_slept": 8, "good_sleep": True},
        ]
        fig = monthly_sleep_chart()
        assert fig is not None


class TestSleepHistoryDF:
    """Test _sleep_history_df resilience against service-layer failures."""

    @patch(
        "app_layer.app.get_sleep_history", side_effect=Exception("db connection lost")
    )
    def test_sleep_history_df_handles_db_error(self, mock_history):
        """When get_sleep_history raises, _sleep_history_df returns empty DF instead of crashing."""
        from app_layer import app as app_module

        df = app_module._sleep_history_df()
        assert df.empty
        assert list(df.columns) == ["todays_date", "hours_slept", "good_sleep"]

    @patch("app_layer.app.get_sleep_history", return_value=[])
    def test_sleep_history_df_empty_when_no_rows(self, mock_history):
        """When get_sleep_history returns [], _sleep_history_df returns empty DF."""
        from app_layer import app as app_module

        df = app_module._sleep_history_df()
        assert df.empty


class TestRefreshStatsFatigue:
    """Test refresh_stats fatigue text distinguishes error vs no-data."""

    @patch(
        "app_layer.app.did_sleep_eight_hours_last_night",
        side_effect=Exception("missing SQL file"),
    )
    @patch(
        "app_layer.app.get_sleep_history",
        return_value=[
            {
                "todays_date": datetime.now(),
                "hours_slept": 8,
                "minutes_slept": 0,
                "good_sleep": True,
            }
        ],
    )
    @patch("app_layer.app.get_total_steps", return_value=0)
    @patch("app_layer.app.get_total_calories_burnt", return_value=0)
    @patch("app_layer.app.get_total_miles_walked", return_value="0.0")
    @patch("app_layer.app.get_total_sleep_time", return_value=(0, 0))
    @patch("app_layer.app.get_latest_streak", return_value=0)
    @patch("app_layer.app.get_total_days", return_value=0)
    @patch("app_layer.app.did_log_walk_today", return_value=False)
    @patch("app_layer.app.did_log_sleep_today", return_value=False)
    @patch("app_layer.app.get_todays_steps", return_value=0)
    @patch("app_layer.app.get_walk_history", return_value=[])
    def test_refresh_stats_unable_to_check_when_data_exists(
        self,
        mock_walk_history,
        mock_todays_steps,
        mock_slept_today,
        mock_walked_today,
        mock_total_days,
        mock_streak,
        mock_sleep_time,
        mock_miles,
        mock_calories,
        mock_steps,
        mock_sleep_history,
        mock_fatigue,
    ):
        """When fatigue check errors but sleep data exists, show 'Unable to check sleep quality'."""
        stats, status, *_ignored = refresh_stats(0)
        sleep_card = status[1]
        assert "Unable to check sleep quality" in str(sleep_card.children)

    @patch(
        "app_layer.app.did_sleep_eight_hours_last_night",
        side_effect=Exception("missing SQL file"),
    )
    @patch("app_layer.app.get_sleep_history", return_value=[])
    @patch("app_layer.app.get_total_steps", return_value=0)
    @patch("app_layer.app.get_total_calories_burnt", return_value=0)
    @patch("app_layer.app.get_total_miles_walked", return_value="0.0")
    @patch("app_layer.app.get_total_sleep_time", return_value=(0, 0))
    @patch("app_layer.app.get_latest_streak", return_value=0)
    @patch("app_layer.app.get_total_days", return_value=0)
    @patch("app_layer.app.did_log_walk_today", return_value=False)
    @patch("app_layer.app.did_log_sleep_today", return_value=False)
    @patch("app_layer.app.get_todays_steps", return_value=0)
    @patch("app_layer.app.get_walk_history", return_value=[])
    def test_refresh_stats_no_sleep_data_when_none_exists(
        self,
        mock_walk_history,
        mock_todays_steps,
        mock_slept_today,
        mock_walked_today,
        mock_total_days,
        mock_streak,
        mock_sleep_time,
        mock_miles,
        mock_calories,
        mock_steps,
        mock_sleep_history,
        mock_fatigue,
    ):
        """When fatigue check errors and no sleep data exists, show 'No sleep data'."""
        stats, status, *_ignored = refresh_stats(0)
        sleep_card = status[1]
        assert "No sleep data" in str(sleep_card.children)


class TestCreateLayout:
    """Test the assembled dashboard layout wires up the expected components."""

    @staticmethod
    def _collect_ids(node, ids):
        """Recursively collect component ids from a layout tree."""
        if hasattr(node, "id") and getattr(node, "id") is not None:
            ids.add(node.id)
        children = getattr(node, "children", None)
        if children is None:
            return
        if isinstance(children, list):
            for child in children:
                TestCreateLayout._collect_ids(child, ids)
        else:
            TestCreateLayout._collect_ids(children, ids)

    def test_layout_contains_expected_component_ids(self):
        layout = create_layout()
        assert layout.className == "container"  # type: ignore
        ids = set()
        self._collect_ids(layout, ids)
        expected = {
            "current-date",
            "daily-quote",
            "stat-grid",
            "status-grid",
            "walk-location",
            "walk-steps",
            "walk-calories",
            "walk-miles",
            "submit-walk",
            "walk-output",
            "sleep-hours",
            "sleep-minutes",
            "sleep-quality-store",
            "submit-sleep",
            "sleep-output",
            "weather-display",
            "skyrim-display",
            "refresh-interval",
            "weekly-steps-chart",
            "monthly-sleep-chart",
            "sleep-quality-pie",
            "location-pie",
            "history-table",
            "toast-container",
        }
        assert expected.issubset(ids)


class TestQuoteResilience:
    """The layout must build even if the quote service is down."""

    @patch(
        "app_layer.app.get_random_quote", side_effect=Exception("quote service down")
    )
    def test_create_layout_survives_quote_service_failure(self, mock_quote):
        layout = create_layout()
        assert layout is not None
        assert layout.className == "container"  # type: ignore


class TestUpdateWeather:
    """Test the weather widget callback."""

    @patch("app_layer.app.get_weather_data")
    def test_update_weather_renders_details(self, mock_weather):
        mock_weather.return_value = pd.DataFrame(
            [
                {
                    "date": "2026-12-14",
                    "temperature_2m_min": 1.5,
                    "temperature_2m_max": 9.4,
                    "sunrise": int(datetime(2026, 12, 14, 7, 30).timestamp()),
                    "sunset": int(datetime(2026, 12, 14, 15, 45).timestamp()),
                    "rain_sum": 2.0,
                    "snowfall_sum": 0.0,
                }
            ]
        )
        result = update_weather(0)
        html_str = str(result)
        assert "14 Dec" in html_str
        assert "2\u00b0C / 9\u00b0C" in html_str
        assert "Rainfall" in html_str

    @patch("app_layer.app.get_weather_data", return_value=pd.DataFrame())
    def test_update_weather_no_data(self, mock_weather):
        assert update_weather(0) == "No weather data available."

    @patch("app_layer.app.get_weather_data", side_effect=Exception("api down"))
    def test_update_weather_error(self, mock_weather):
        assert "Could not load weather" in update_weather(0)


class TestUpdateSkyrim:
    """Test the Skyrim journey widget callback."""

    @patch("app_layer.app.skyrim_journey")
    def test_update_skyrim_renders_route(self, mock_journey):
        mock_journey.return_value = ("Whiterun", "Solitude", 12_500, 2)
        result = update_skyrim(0, 0)
        html_str = str(result)
        assert "From Whiterun to Solitude" in html_str
        assert "Steps remaining: 12,500" in html_str
        assert "Loops: 2" in html_str

    @patch("app_layer.app.skyrim_journey", side_effect=Exception("journey failed"))
    def test_update_skyrim_error(self, mock_journey):
        assert "Could not load journey" in update_skyrim(0, 0)


class TestRefreshStatsYesterdaysSteps:
    """The not-logged-yet walk status should show yesterday's steps."""

    @patch("app_layer.app.get_total_steps", return_value=0)
    @patch("app_layer.app.get_total_calories_burnt", return_value=0)
    @patch("app_layer.app.get_total_miles_walked", return_value="0.0")
    @patch("app_layer.app.get_total_sleep_time", return_value=(0, 0))
    @patch("app_layer.app.get_latest_streak", return_value=0)
    @patch("app_layer.app.get_total_days", return_value=0)
    @patch("app_layer.app.did_log_walk_today", return_value=False)
    @patch("app_layer.app.did_log_sleep_today", return_value=False)
    @patch("app_layer.app.get_todays_steps", return_value=0)
    @patch("app_layer.app.did_sleep_eight_hours_last_night", return_value=None)
    @patch("app_layer.app.get_sleep_history", return_value=[])
    def test_refresh_stats_shows_yesterdays_steps(
        self,
        mock_steps,
        mock_calories,
        mock_miles,
        mock_sleep_time,
        mock_streak,
        mock_total_days,
        mock_walked_today,
        mock_slept_today,
        mock_todays_steps,
        mock_fatigue,
        mock_sleep_history,
    ):
        yesterday = (datetime.now().date() - timedelta(days=1)).isoformat()
        with patch(
            "app_layer.app.get_walk_history",
            return_value=[
                {
                    "todays_date": yesterday,
                    "steps_walked": 4_000,
                    "walk_location": "Park",
                }
            ],
        ):
            stats, status, *_ignored = refresh_stats(0)
        status_html = str(status[0])
        assert "Not Logged Yet" in status_html
        assert "Yesterday's Steps: 4,000" in status_html


class TestStatCardClasses:
    """Test stat card class name combinations."""

    def test_stat_card_default_classes(self):
        assert stat_card("👟", "Steps", "1", "", "").className == "stat-card"  # type: ignore

    def test_stat_card_with_value_and_card_classes(self):
        assert (
            stat_card("🔥", "Streak", "5 days", "crimson", "streak-active").className  # type: ignore
            == "stat-card streak-active"
        )
        assert stat_card("🌙", "Sleep", "7h 0m", "green", "").className == "stat-card"  # type: ignore
        assert (
            stat_card("🌙", "Sleep", "7h 0m", "green", "stacked").className  # type: ignore
            == "stat-card stacked"
        )


class TestSleepQualityPieValues:
    """Test the sleep quality pie with uniform good/bad histories."""

    @patch("app_layer.app.get_sleep_history")
    def test_pie_all_good_sleep(self, mock_history):
        today = datetime.now()
        mock_history.return_value = [
            {
                "todays_date": today,
                "hours_slept": 8,
                "minutes_slept": 0,
                "good_sleep": True,
            },
            {
                "todays_date": today,
                "hours_slept": 7,
                "minutes_slept": 30,
                "good_sleep": True,
            },
        ]
        fig = sleep_quality_pie()
        assert list(fig.data[0].values) == [2, 0]

    @patch("app_layer.app.get_sleep_history")
    def test_pie_all_bad_sleep(self, mock_history):
        today = datetime.now()
        mock_history.return_value = [
            {
                "todays_date": today,
                "hours_slept": 4,
                "minutes_slept": 0,
                "good_sleep": False,
            },
        ]
        fig = sleep_quality_pie()
        assert list(fig.data[0].values) == [0, 1]


class TestLocationPieEmpty:
    @patch("app_layer.app.get_walk_history", return_value=[])
    def test_location_pie_empty_history(self, mock_history):
        fig = location_pie()
        assert fig is not None
        assert hasattr(fig, "data")


class TestMain:
    def test_main_runs_app_on_configured_host_and_port(self, monkeypatch):
        from app_layer import app as app_module

        calls = []
        monkeypatch.setattr(
            app_module.app,
            "run",
            lambda host, port, debug: calls.append((host, port, debug)),
        )
        app_module.main()
        assert calls == [("0.0.0.0", 8050, True)]


class TestChartEmptyData:
    """Test chart helpers degrade gracefully with no data."""

    @patch("app_layer.app.get_walk_history", return_value=[])
    def test_weekly_steps_chart_empty_history(self, mock_history):
        fig = weekly_steps_chart()
        assert fig is not None
        assert hasattr(fig, "data")
        assert "No walk data yet" in fig.layout.title.text

    @patch("app_layer.app.get_sleep_history", return_value=[])
    def test_monthly_sleep_chart_empty_history(self, mock_history):
        fig = monthly_sleep_chart()
        assert fig is not None
        assert hasattr(fig, "data")
        assert "No sleep data yet" in fig.layout.title.text

    @patch("app_layer.app.get_sleep_history", return_value=[])
    def test_sleep_quality_pie_empty_history(self, mock_history):
        fig = sleep_quality_pie()
        assert fig is not None
        assert hasattr(fig, "data")
        assert "No sleep data yet" in fig.layout.title.text


class TestWalkHistoryDF:
    """Test _walk_history_df resilience against service-layer failures."""

    @patch(
        "app_layer.app.get_walk_history", side_effect=Exception("db connection lost")
    )
    def test_walk_history_df_handles_db_error(self, mock_history):
        """When get_walk_history raises, _walk_history_df returns empty DF instead of crashing."""
        from app_layer import app as app_module

        df = app_module._walk_history_df()
        assert df.empty
        assert list(df.columns) == ["todays_date", "steps_walked", "walk_location"]

    @patch("app_layer.app.get_walk_history", return_value=[])
    def test_walk_history_df_empty_when_no_rows(self, mock_history):
        """When get_walk_history returns [], _walk_history_df returns empty DF."""
        from app_layer import app as app_module

        df = app_module._walk_history_df()
        assert df.empty
        assert list(df.columns) == ["todays_date", "steps_walked", "walk_location"]


class TestRefreshStatsWalkHistoryError:
    """Test refresh_stats resilience when walk history fetch fails."""

    @patch("app_layer.app.get_total_steps", return_value=0)
    @patch("app_layer.app.get_total_calories_burnt", return_value=0)
    @patch("app_layer.app.get_total_miles_walked", return_value="0.0")
    @patch("app_layer.app.get_total_sleep_time", return_value=(0, 0))
    @patch("app_layer.app.get_latest_streak", return_value=0)
    @patch("app_layer.app.get_total_days", return_value=0)
    @patch("app_layer.app.did_log_walk_today", return_value=False)
    @patch("app_layer.app.did_log_sleep_today", return_value=False)
    @patch("app_layer.app.get_todays_steps", return_value=0)
    @patch("app_layer.app.did_sleep_eight_hours_last_night", return_value=None)
    @patch("app_layer.app.get_sleep_history", return_value=[])
    @patch("app_layer.app.get_walk_history", side_effect=Exception("db down"))
    def test_refresh_stats_walk_history_error_degrades_gracefully(
        self,
        mock_walk_history,
        mock_sleep_history,
        mock_fatigue,
        mock_todays_steps,
        mock_slept_today,
        mock_walked_today,
        mock_total_days,
        mock_streak,
        mock_sleep_time,
        mock_miles,
        mock_calories,
        mock_steps,
    ):
        """When get_walk_history raises, refresh_stats still returns valid output."""
        stats, status, walk_msg, sleep_msg, walk_cls, sleep_cls = refresh_stats(0)
        assert len(stats) == 6
        assert len(status) == 2
        assert walk_msg == ""
        assert sleep_msg == ""
        assert walk_cls == "output-message"
        assert sleep_cls == "output-message"


class TestSubmitWalkBackupFailure:
    """Test walk submission continues when backup/export steps fail."""

    @patch("app_layer.app.did_log_walk_today", return_value=False)
    @patch("app_layer.app.insert_walk")
    @patch("app_layer.app.validate_walk")
    @patch("app_layer.app.validate_streak", return_value=True)
    @patch("app_layer.app.update_streak")
    @patch(
        "app_layer.app.export_tables_to_spreadsheets",
        side_effect=Exception("export failed"),
    )
    @patch("app_layer.app.perform_daily_pg_backup")
    def test_submit_walk_export_failure_does_not_crash(
        self,
        mock_backup,
        mock_export,
        mock_update_streak,
        mock_validate_streak,
        mock_validate_walk,
        mock_insert_walk,
        mock_did_log,
    ):
        msg, *_ignored, cls = submit_walk(1, "Park", "7500", "300", "4.2")
        assert "Walk recorded! Streak maintained" in msg
        assert cls == "output-message visible success"
        mock_insert_walk.assert_called_once()
        mock_update_streak.assert_called_once()


class TestChartUpdateCallbacks:
    """Test the chart update callbacks return figures."""

    @patch("app_layer.app.weekly_steps_chart")
    def test_update_weekly_chart(self, mock_chart):
        mock_chart.return_value = "figure"
        result = update_weekly_chart(0)
        assert result == "figure"

    @patch("app_layer.app.monthly_sleep_chart")
    def test_update_monthly_chart(self, mock_chart):
        mock_chart.return_value = "figure"
        result = update_monthly_chart(0)
        assert result == "figure"

    @patch("app_layer.app.sleep_quality_pie")
    def test_update_sleep_pie(self, mock_chart):
        mock_chart.return_value = "figure"
        result = update_sleep_pie(0)
        assert result == "figure"

    @patch("app_layer.app.location_pie")
    def test_update_location_pie(self, mock_chart):
        mock_chart.return_value = "figure"
        result = update_location_pie(0)
        assert result == "figure"


class TestUpdateQuoteErrorPath:
    """Test the update_quote exception path degrades gracefully."""

    @patch(
        "app_layer.app.get_random_quote", side_effect=Exception("quote service down")
    )
    def test_update_quote_falls_back_when_service_fails(self, mock_quote):
        result = update_quote(0)
        assert result == '"One step at a time, the Dragonborn walks onward."'


class TestRefreshStatsFatigueFalse:
    """Test refresh_stats when the fatigue check explicitly returns False."""

    @patch("app_layer.app.did_sleep_eight_hours_last_night", return_value=False)
    @patch("app_layer.app.get_total_steps", return_value=0)
    @patch("app_layer.app.get_total_calories_burnt", return_value=0)
    @patch("app_layer.app.get_total_miles_walked", return_value="0.0")
    @patch("app_layer.app.get_total_sleep_time", return_value=(0, 0))
    @patch("app_layer.app.get_latest_streak", return_value=0)
    @patch("app_layer.app.get_total_days", return_value=0)
    @patch("app_layer.app.did_log_walk_today", return_value=False)
    @patch("app_layer.app.did_log_sleep_today", return_value=False)
    @patch("app_layer.app.get_todays_steps", return_value=0)
    @patch("app_layer.app.get_sleep_history", return_value=[])
    @patch("app_layer.app.get_walk_history", return_value=[])
    def test_refresh_stats_fatigue_false_shows_warning(
        self,
        mock_walk_history,
        mock_sleep_history,
        mock_todays_steps,
        mock_slept_today,
        mock_walked_today,
        mock_total_days,
        mock_streak,
        mock_sleep_time,
        mock_miles,
        mock_calories,
        mock_steps,
        mock_fatigue,
    ):
        stats, status, *_ignored = refresh_stats(0)
        sleep_card = status[1]
        assert "Warning! Fatigued!" in str(sleep_card.children)


class TestUpdateWeatherSnow:
    """Test the weather widget renders a snowfall detail when snow > 0."""

    @patch("app_layer.app.get_weather_data")
    def test_update_weather_renders_snowfall(self, mock_weather):
        mock_weather.return_value = pd.DataFrame(
            [
                {
                    "date": "2026-12-14",
                    "temperature_2m_min": -5.0,
                    "temperature_2m_max": 2.0,
                    "sunrise": int(datetime(2026, 12, 14, 7, 30).timestamp()),
                    "sunset": int(datetime(2026, 12, 14, 15, 45).timestamp()),
                    "rain_sum": 0.0,
                    "snowfall_sum": 4.0,
                }
            ]
        )
        result = update_weather(0)
        html_str = str(result)
        assert "Snowfall" in html_str
        assert "4 mm" in html_str or "4 cm" in html_str


class TestUpdateHistorySleepError:
    """Test update_history when sleep history fetch fails but walk history succeeds."""

    @patch("app_layer.app.get_walk_history")
    @patch("app_layer.app.get_sleep_history", side_effect=Exception("db down"))
    def test_update_history_sleep_fetch_error_degrades_gracefully(
        self, mock_sleep_history, mock_walk_history
    ):
        mock_walk_history.return_value = [
            {
                "todays_date": datetime.now(),
                "steps_walked": 7500,
                "walk_location": "Park",
            },
        ]
        result = update_history(0)
        assert result is not None
