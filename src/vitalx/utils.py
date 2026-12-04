from pathlib import Path

DBO = (Path(__file__).parent.parent.parent / "dbo").resolve()
CREATES_DBO = DBO / "creates"
ANALYTICS_DBO = DBO / "analytics"
PROJECT_ROOT = (Path(__file__).parent.parent.parent).resolve()
LOG_DIR = PROJECT_ROOT / "logs"
LOG_FILE = LOG_DIR / "vitalx.log"
EXPORTS_FOLDER = PROJECT_ROOT / "exports"
SCHEMAS = [
    "create_vitalx_walk_table.sql",
    "create_vitalx_sleep_table.sql",
    "create_vitalx_walk_streak_table.sql",
    "create_weather_table.sql",
]
DEFAULT_STATE = {
    "id_count": 0,
    "steps": 0,
    "last_checked_date": None,
    "last_todays_steps": 0,
    "loop_times": 0,
}
