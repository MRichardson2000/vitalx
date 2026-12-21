from typer.testing import CliRunner
from unittest.mock import patch
from vitalx.cli import app
from vitalx.exceptions import ValidationError, DatabaseError

runner = CliRunner()


class TestCliLogWalk:
    """Test the log-walk CLI command."""

    def test_log_walk_success(self):
        with patch("vitalx.cli.insert_walk"), patch("vitalx.cli.VitalXWalk"):
            result = runner.invoke(
                app, ["log-walk", "7500", "300", "--miles", "4.2", "--location", "Park"]
            )
        assert result.exit_code == 0
        assert "Walk logged" in result.output

    def test_log_walk_success_without_location(self):
        with patch("vitalx.cli.insert_walk"), patch("vitalx.cli.VitalXWalk"):
            result = runner.invoke(app, ["log-walk", "7500", "300"])
        assert result.exit_code == 0
        assert "Walk logged" in result.output

    def test_log_walk_validation_error(self):
        with (
            patch(
                "vitalx.cli.insert_walk",
                side_effect=ValidationError("Steps walked must be greater than 0"),
            ),
            patch("vitalx.cli.VitalXWalk"),
        ):
            result = runner.invoke(app, ["log-walk", "0", "300"])
        assert result.exit_code == 1
        assert "Validation error" in result.stderr

    def test_log_walk_database_error(self):
        with (
            patch(
                "vitalx.cli.insert_walk", side_effect=DatabaseError("connection lost")
            ),
            patch("vitalx.cli.VitalXWalk"),
        ):
            result = runner.invoke(app, ["log-walk", "7500", "300"])
        assert result.exit_code == 1
        assert "Database error" in result.stderr


class TestCliLogSleep:
    """Test the log-sleep CLI command."""

    def test_log_sleep_success_good(self):
        with patch("vitalx.cli.insert_sleep"), patch("vitalx.cli.VitalXSleep"):
            result = runner.invoke(app, ["log-sleep", "8", "0"])
        assert result.exit_code == 0
        assert "Sleep logged" in result.output
        assert "good sleep" in result.output

    def test_log_sleep_success_bad(self):
        with patch("vitalx.cli.insert_sleep"), patch("vitalx.cli.VitalXSleep"):
            result = runner.invoke(app, ["log-sleep", "5", "30", "--bad-sleep"])
        assert result.exit_code == 0
        assert "Sleep logged" in result.output
        assert "bad sleep" in result.output

    def test_log_sleep_validation_error(self):
        with (
            patch(
                "vitalx.cli.insert_sleep", side_effect=ValidationError("blank hours")
            ),
            patch("vitalx.cli.VitalXSleep"),
        ):
            result = runner.invoke(app, ["log-sleep", "0", "0"])
        assert result.exit_code == 1
        assert "Validation error" in result.stderr

    def test_log_sleep_database_error(self):
        with (
            patch(
                "vitalx.cli.insert_sleep", side_effect=DatabaseError("connection lost")
            ),
            patch("vitalx.cli.VitalXSleep"),
        ):
            result = runner.invoke(app, ["log-sleep", "8", "0"])
        assert result.exit_code == 1
        assert "Database error" in result.stderr


class TestCliSummary:
    """Test the summary CLI command."""

    def test_summary_success(self):
        with (
            patch("vitalx.cli.get_total_steps", return_value=10000),
            patch("vitalx.cli.get_total_sleep_time", return_value=(7, 30)),
            patch("vitalx.cli.get_total_calories_burnt", return_value=500),
            patch("vitalx.cli.get_total_miles_walked", return_value="10.5"),
            patch("vitalx.cli.get_total_days", return_value=10),
            patch("vitalx.cli.get_latest_streak", return_value=5),
        ):
            result = runner.invoke(app, ["summary"])
        assert result.exit_code == 0
        assert "VitalX Summary" in result.output
        assert "Total days logged:        10" in result.output
        assert "Total steps walked:       10,000" in result.output
        assert "Current streak:           5 days" in result.output

    def test_summary_single_day_streak_grammar(self):
        with (
            patch("vitalx.cli.get_total_steps", return_value=1000),
            patch("vitalx.cli.get_total_sleep_time", return_value=(0, 0)),
            patch("vitalx.cli.get_total_calories_burnt", return_value=100),
            patch("vitalx.cli.get_total_miles_walked", return_value="1.0"),
            patch("vitalx.cli.get_total_days", return_value=1),
            patch("vitalx.cli.get_latest_streak", return_value=1),
        ):
            result = runner.invoke(app, ["summary"])
        assert result.exit_code == 0
        assert "Current streak:           1 day" in result.output

    def test_summary_database_error(self):
        with patch("vitalx.cli.get_total_steps", side_effect=DatabaseError("down")):
            result = runner.invoke(app, ["summary"])
        assert result.exit_code == 1
        assert "Database error" in result.stderr


class TestCliWalkSummary:
    """Test the walk-summary CLI command."""

    def test_walk_summary_with_data(self):
        with patch(
            "vitalx.cli.get_last_seven_days_walk_data",
            return_value=[
                {"steps_walked": 7000, "calories_burnt": 300, "miles_walked": 4.0},
                {"steps_walked": 8000, "calories_burnt": 350, "miles_walked": 5.0},
            ],
        ):
            result = runner.invoke(app, ["walk-summary"])
        assert result.exit_code == 0
        assert "Walk summary" in result.output
        assert "Average steps:  7,500" in result.output

    def test_walk_summary_empty(self):
        with patch("vitalx.cli.get_last_seven_days_walk_data", return_value=[]):
            result = runner.invoke(app, ["walk-summary"])
        assert result.exit_code == 0
        assert "No walk data found" in result.output

    def test_walk_summary_database_error(self):
        with patch(
            "vitalx.cli.get_last_seven_days_walk_data",
            side_effect=DatabaseError("down"),
        ):
            result = runner.invoke(app, ["walk-summary"])
        assert result.exit_code == 1
        assert "Database error" in result.stderr

    def test_walk_summary_passes_days_to_service(self):
        with patch(
            "vitalx.cli.get_last_seven_days_walk_data",
            return_value=[
                {"steps_walked": 7000, "calories_burnt": 300, "miles_walked": 4.0},
            ],
        ) as mock_walk_data:
            result = runner.invoke(app, ["walk-summary", "--days", "14"])
        assert result.exit_code == 0
        mock_walk_data.assert_called_once_with(days=14)
        assert "Walk summary (last 14 days)" in result.output


class TestCliStatus:
    """Test the status CLI command."""

    def test_status_both_logged(self):
        with (
            patch("vitalx.cli.did_log_walk_today", return_value=True),
            patch("vitalx.cli.did_log_sleep_today", return_value=True),
        ):
            result = runner.invoke(app, ["status"])
        assert result.exit_code == 0
        assert "Walk logged today:  Yes" in result.output
        assert "Sleep logged today: Yes" in result.output

    def test_status_neither_logged(self):
        with (
            patch("vitalx.cli.did_log_walk_today", return_value=False),
            patch("vitalx.cli.did_log_sleep_today", return_value=False),
        ):
            result = runner.invoke(app, ["status"])
        assert result.exit_code == 0
        assert "Walk logged today:  No" in result.output
        assert "Sleep logged today: No" in result.output

    def test_status_database_error(self):
        with patch("vitalx.cli.did_log_walk_today", side_effect=DatabaseError("down")):
            result = runner.invoke(app, ["status"])
        assert result.exit_code == 1
        assert "Database error" in result.stderr
