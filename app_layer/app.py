"""VitalX Gothic Dashboard — front-end application layer.

Builds the Dash layout and wires up callbacks for walk/sleep entry forms,
chart rendering, weather/Skyrim widgets, and history display. Communicates
with the backend service layer via read-only API calls; does not modify
database or service code.
"""

from pathlib import Path
import sys

sys.path.insert(
    0, str(Path(__file__).parent.parent)
)  # project root: makes api, skyrim importable
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))  # src/vitalx

import pandas as pd
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any
import dash
from dash import Dash, dcc, html, Input, Output, State, callback_context
import plotly.graph_objects as go

from api.music.music import music_pipeline, view_artist_selections
from api.openmeteo.weather_api import get_weather_data
from src.vitalx.pg_backup import perform_daily_pg_backup
from src.vitalx.extraction import export_tables_to_spreadsheets
from src.vitalx.service import (
    did_sleep_eight_hours_last_night,
    get_latest_streak,
    get_total_sleep_time,
    get_total_steps,
    get_total_miles_walked,
    insert_sleep,
    insert_walk,
    update_streak,
    validate_streak,
    did_log_walk_today,
    did_log_sleep_today,
    get_walk_history,
    get_sleep_history,
    get_todays_steps,
    get_total_days,
    get_total_calories_burnt,
)
from src.vitalx.vitalx import VitalXSleep, VitalXWalk
from vitalx.exceptions import DatabaseError, ValidationError
from src.vitalx.logger import get_logger, setup_logging
from src.vitalx.quotes import get_random_quote
from skyrim.skyrim import skyrim_journey
from src.vitalx.validation import validate_walk, validate_sleep


setup_logging()
logger = get_logger(__name__)
app = Dash(__name__, prevent_initial_callbacks=False, suppress_callback_exceptions=True)
server = app.server


def _daily_quote() -> str:
    """Return the daily quote, degrading gracefully if the quote service fails.

    The quote is rendered when the layout is built, so a failing quote
    service must never prevent the dashboard from loading.
    """
    try:
        return get_random_quote()
    except Exception as e:
        logger.error("Failed to load daily quote: %s", e, exc_info=True)
        return "One step at a time, the Dragonborn walks onward."


# Gothic colour palette
CRIMSON = "#B22222"
CRIMSON_GLOW = "#FF4D4D"
DARK_RED = "#8B0000"
DEEP_RED = "#4A0000"
MAROON = "#5A1111"
OBSIDIAN = "#0A0A0A"
CHARCOAL = "#141414"
OFF_WHITE = "#F0E6E6"
MUTED = "#8A6D6D"
SUCCESS_GREEN = "#2D5A27"
# Translucent crimson fill for chart areas (CRIMSON at 15% opacity).
CRIMSON_FILL = "rgba(178, 34, 34, 0.15)"

# Artists of the Day — number of artists to display on the dashboard.
ARTISTS_OF_THE_DAY_LIMIT = 3

# Daily goals — targets used by the goal progress widgets.
DAILY_STEP_GOAL = 6_000
DAILY_SLEEP_GOAL_HOURS = 8


# ──────────────────────────────────────────────────────────────
# Chart data helpers (read-only; compute from service layer)
# ──────────────────────────────────────────────────────────────
def _walk_history_df() -> pd.DataFrame:
    """Load walk history into a DataFrame indexed by date.

    Returns an empty DataFrame with the expected columns when no rows exist.
    If the service layer raises an error, logs it and returns an empty
    DataFrame so the charts degrade gracefully instead of crashing.
    """
    try:
        rows = get_walk_history()
    except Exception as e:
        logger.error("Failed to load walk history: %s", e, exc_info=True)
        return pd.DataFrame(columns=["todays_date", "steps_walked", "walk_location"])
    if not rows:
        return pd.DataFrame(columns=["todays_date", "steps_walked", "walk_location"])
    df = pd.DataFrame(rows)
    df["todays_date"] = pd.to_datetime(df["todays_date"]).dt.date
    return df


def _sleep_history_df() -> pd.DataFrame:
    """Load sleep history into a DataFrame indexed by date.

    Returns an empty DataFrame with the expected columns when no rows exist.
    If the service layer raises an error, logs it and returns an empty
    DataFrame so the charts degrade gracefully instead of crashing.
    """
    try:
        rows = get_sleep_history()
    except Exception as e:
        logger.error("Failed to load sleep history: %s", e, exc_info=True)
        return pd.DataFrame(columns=["todays_date", "hours_slept", "good_sleep"])
    if not rows:
        return pd.DataFrame(columns=["todays_date", "hours_slept", "good_sleep"])
    df = pd.DataFrame(rows)
    df["todays_date"] = pd.to_datetime(df["todays_date"]).dt.date
    return df


def weekly_steps_chart() -> go.Figure:
    """Build a 7-day steps line chart from walk history."""
    df = _walk_history_df()
    fig = go.Figure()
    if df.empty:
        fig.update_layout(
            title="No walk data yet",
            paper_bgcolor=CHARCOAL,
            plot_bgcolor=CHARCOAL,
            font_color=OFF_WHITE,
        )
        return fig

    today = datetime.now().date()
    start = today - timedelta(days=6)
    date_range = [d.date() for d in pd.date_range(start, today, freq="D")]
    daily = (
        df.groupby("todays_date")["steps_walked"]
        .sum()
        .reindex(date_range, fill_value=0)
    )

    fig.add_trace(
        go.Scatter(
            x=[str(d) for d in daily.index],
            y=daily.values,
            mode="lines+markers",
            line=dict(color=CRIMSON, width=3),
            marker=dict(size=8, color=CRIMSON_GLOW, line=dict(width=2, color=OBSIDIAN)),
            fill="tozeroy",
            fillcolor=CRIMSON_FILL,
        )
    )
    fig.update_layout(
        title="Steps — Last 7 Days",
        xaxis_title="Date",
        yaxis_title="Steps",
        paper_bgcolor=CHARCOAL,
        plot_bgcolor=CHARCOAL,
        font_color=OFF_WHITE,
        xaxis=dict(gridcolor=DARK_RED, tickangle=45),
        yaxis=dict(gridcolor=DARK_RED),
        margin=dict(t=60, b=60, l=60, r=40),
        height=320,
    )
    return fig


def monthly_sleep_chart() -> go.Figure:
    """Build a 30-day average sleep-hours bar chart from sleep history."""
    df = _sleep_history_df()
    fig = go.Figure()
    if df.empty:
        fig.update_layout(
            title="No sleep data yet",
            paper_bgcolor=CHARCOAL,
            plot_bgcolor=CHARCOAL,
            font_color=OFF_WHITE,
        )
        return fig

    today = datetime.now().date()
    start = today - timedelta(days=29)
    date_range = [d.date() for d in pd.date_range(start, today, freq="D")]
    daily = (
        df.assign(hours=df["hours_slept"] + df.get("minutes_slept", 0) / 60)
        .groupby("todays_date")["hours"]
        .mean()
        .reindex(date_range, fill_value=0)
    )

    colors = [SUCCESS_GREEN if v >= 8 else CRIMSON for v in daily.values]
    fig.add_trace(
        go.Bar(
            x=[str(d) for d in daily.index],
            y=daily.values,
            marker_color=colors,
            marker_line=dict(width=1, color=OBSIDIAN),
        )
    )
    fig.update_layout(
        title="Avg Sleep — Last 30 Days",
        xaxis_title="Date",
        yaxis_title="Hours",
        paper_bgcolor=CHARCOAL,
        plot_bgcolor=CHARCOAL,
        font_color=OFF_WHITE,
        xaxis=dict(gridcolor=DARK_RED, tickangle=45),
        yaxis=dict(gridcolor=DARK_RED, range=[0, max(12, daily.max() * 1.2)]),
        margin=dict(t=60, b=60, l=60, r=40),
        height=320,
    )
    return fig


def sleep_quality_pie() -> go.Figure:
    """Build an all-time good vs bad sleep pie chart."""
    df = _sleep_history_df()
    fig = go.Figure()
    if df.empty:
        fig.update_layout(
            title="No sleep data yet",
            paper_bgcolor=CHARCOAL,
            plot_bgcolor=CHARCOAL,
            font_color=OFF_WHITE,
        )
        return fig

    good = int(df["good_sleep"].sum()) if "good_sleep" in df.columns else 0
    bad = len(df) - good

    fig.add_trace(
        go.Pie(
            labels=["Good Sleep", "Bad Sleep"],
            values=[good, bad],
            marker=dict(
                colors=[SUCCESS_GREEN, CRIMSON], line=dict(color=OBSIDIAN, width=2)
            ),
            hole=0.4,
            textinfo="label+percent",
            textfont=dict(color=OFF_WHITE, size=12),
        )
    )
    fig.update_layout(
        title="Sleep Quality — All Time",
        paper_bgcolor=CHARCOAL,
        plot_bgcolor=CHARCOAL,
        font_color=OFF_WHITE,
        margin=dict(t=60, b=40, l=40, r=40),
        height=320,
        showlegend=True,
        legend=dict(font=dict(color=OFF_WHITE), bgcolor=CHARCOAL, bordercolor=DARK_RED),
    )
    return fig


def location_pie() -> go.Figure:
    """Build a favourite walk locations pie chart (top 5 locations)."""
    df = _walk_history_df()
    fig = go.Figure()
    if df.empty or "walk_location" not in df.columns:
        fig.update_layout(
            title="No walk locations yet",
            paper_bgcolor=CHARCOAL,
            plot_bgcolor=CHARCOAL,
            font_color=OFF_WHITE,
        )
        return fig
    loc_counts = df["walk_location"].value_counts().head(5)
    fig.add_trace(
        go.Pie(
            labels=loc_counts.index.tolist(),
            values=loc_counts.values.tolist(),
            marker=dict(
                colors=[
                    CRIMSON,
                    DARK_RED,
                    CRIMSON_GLOW,
                    MAROON,
                    DEEP_RED,
                ],
                line=dict(color=OBSIDIAN, width=2),
            ),
            hole=0.4,
            textinfo="label+percent",
            textfont=dict(color=OFF_WHITE, size=11),
        )
    )
    fig.update_layout(
        title="Top Walk Locations",
        paper_bgcolor=CHARCOAL,
        plot_bgcolor=CHARCOAL,
        font_color=OFF_WHITE,
        margin=dict(t=60, b=40, l=40, r=40),
        height=320,
        showlegend=True,
        legend=dict(font=dict(color=OFF_WHITE), bgcolor=CHARCOAL, bordercolor=DARK_RED),
    )
    return fig


def _safe_call(func: Callable[[], Any], default: Any) -> Any:
    """Call a service-layer function, returning ``default`` on any failure.

    Keeps the dashboard resilient when the backend service layer is
    temporarily unavailable; failures are logged instead of crashing the UI.

    Args:
        func: Zero-argument callable invoking a service-layer function.
        default: Value returned when the call raises.

    Returns:
        The result of ``func()``, or ``default`` on any exception.
    """
    try:
        return func()
    except Exception as e:
        logger.error(
            "Service call %s failed: %s",
            getattr(func, "__name__", func),
            e,
            exc_info=True,
        )
        return default


def _todays_steps_from_history() -> int:
    """Return today's total steps from walk history.

    Sums ``steps_walked`` across all walk rows whose date matches today.
    Returns 0 on any failure so the dashboard degrades gracefully.
    """
    try:
        rows = get_walk_history()
    except Exception as e:
        logger.error(
            "Failed to load walk history for today's steps: %s", e, exc_info=True
        )
        return 0
    today = datetime.now().date().isoformat()
    total = 0
    for row in rows:
        try:
            if str(pd.to_datetime(row["todays_date"]).date()) == today:
                total += int(row.get("steps_walked", 0) or 0)
        except Exception:
            continue
    return total


def _todays_sleep_from_history() -> tuple[int, int]:
    """Return today's total sleep as ``(hours, minutes)`` from sleep history.

    Sums ``hours_slept`` and ``minutes_slept`` across all sleep rows whose
    date matches today. Returns ``(0, 0)`` on any failure.
    """
    try:
        rows = get_sleep_history()
    except Exception as e:
        logger.error(
            "Failed to load sleep history for today's sleep: %s", e, exc_info=True
        )
        return (0, 0)
    today = datetime.now().date().isoformat()
    hours = 0
    minutes = 0
    for row in rows:
        try:
            if str(pd.to_datetime(row["todays_date"]).date()) == today:
                hours += int(row.get("hours_slept", 0) or 0)
                minutes += int(row.get("minutes_slept", 0) or 0)
        except Exception:
            continue
    # Normalise overflow minutes into hours.
    hours += minutes // 60
    minutes = minutes % 60
    return (hours, minutes)


def _weekly_summary() -> dict[str, int | float | str]:
    """Compute weekly summary statistics from walk and sleep history.

    Walks and sleeps are fetched independently so a failure in one
    service call does not discard data from the other. Returns a dict with
    average steps, average sleep hours, best steps, best sleep hours,
    days active, and total weekly miles walked over the last 7 days.
    """
    walk_rows: list = []
    sleep_rows: list = []
    try:
        walk_rows = get_walk_history()
    except Exception as e:
        logger.error(
            "Failed to load walk history for weekly summary: %s", e, exc_info=True
        )
    try:
        sleep_rows = get_sleep_history()
    except Exception as e:
        logger.error(
            "Failed to load sleep history for weekly summary: %s", e, exc_info=True
        )

    today = datetime.now().date()
    start = today - timedelta(days=6)

    weekly_steps: list[int] = []
    weekly_miles: list[float] = []
    for row in walk_rows:
        try:
            row_date = pd.to_datetime(row["todays_date"]).date()
            if start <= row_date <= today:
                weekly_steps.append(int(row.get("steps_walked", 0) or 0))
                weekly_miles.append(float(row.get("miles_walked", 0) or 0))
        except Exception:
            continue

    weekly_sleep: list[float] = []
    for row in sleep_rows:
        try:
            row_date = pd.to_datetime(row["todays_date"]).date()
            if start <= row_date <= today:
                hours = int(row.get("hours_slept", 0) or 0)
                minutes = int(row.get("minutes_slept", 0) or 0)
                weekly_sleep.append(hours + minutes / 60)
        except Exception:
            continue

    avg_steps = sum(weekly_steps) / len(weekly_steps) if weekly_steps else 0
    avg_sleep = sum(weekly_sleep) / len(weekly_sleep) if weekly_sleep else 0
    best_steps = max(weekly_steps) if weekly_steps else 0
    best_sleep = max(weekly_sleep) if weekly_sleep else 0

    return {
        "avg_steps": round(avg_steps),
        "avg_sleep": round(avg_sleep, 1),
        "best_steps": best_steps,
        "best_sleep": best_sleep,
        "days_active": len(weekly_steps),
        "total_miles": round(sum(weekly_miles), 1),
    }


def _todays_artists(limit: int = ARTISTS_OF_THE_DAY_LIMIT) -> list[str]:
    """Return up to ``limit`` artist names from the music selections JSON.

    Reads the selection file written by the music pipeline and degrades
    gracefully (returning an empty list) when the file is missing or
    unreadable so the dashboard never crashes.
    """
    try:
        selections = view_artist_selections() or []
        return [entry["artist"] for entry in selections][-limit:]
    except Exception as e:
        logger.error("Failed to load music selections: %s", e, exc_info=True)
        return []


def stat_card(
    icon: str, label: str, value: str, value_class: str = "", card_class: str = ""
) -> html.Div:
    """Build a stat card component showing an icon, label, and value."""
    cls = f"stat-card {card_class}".strip()
    return html.Div(
        className=cls,
        children=[
            html.Div(icon, className="stat-icon"),
            html.Div(label, className="stat-label"),
            html.Div(value, className=f"stat-value {value_class}".strip()),
        ],
    )


def status_card(
    title: str,
    badge_text: str,
    badge_class: str,
    detail_text: str,
    detail_class: str = "",
) -> html.Div:
    """Build a status card component with a title, badge, and detail text."""
    return html.Div(
        className=f"status-card {badge_class}",
        children=[
            html.Div(title, className="stat-label"),
            html.Span(badge_text, className=f"status-badge {badge_class}"),
            html.Div(detail_text, className=f"stat-value {detail_class}".strip()),
        ],
    )


def goal_progress_card(
    icon: str,
    label: str,
    current: int,
    goal: int,
    unit: str,
    card_class: str = "",
) -> html.Div:
    """Build a goal progress card showing current vs goal with a progress bar.

    Args:
        icon: Emoji icon to display.
        label: Human-readable label for the goal.
        current: Current value achieved.
        goal: Target value.
        unit: Unit string (e.g. "steps", "minutes").
        card_class: Optional extra CSS class.

    Returns:
        A Dash html.Div representing the goal card.
    """
    pct = min(100, int((current / goal) * 100)) if goal > 0 else 0
    cls = f"goal-card {card_class}".strip()
    return html.Div(
        className=cls,
        children=[
            html.Div(icon, className="stat-icon"),
            html.Div(label, className="stat-label"),
            html.Div(f"{current:,} / {goal:,} {unit}", className="stat-value"),
            html.Div(
                className="progress-container",
                children=[
                    html.Div(
                        className="progress-bar",
                        style={
                            "width": f"{pct}%",
                            "background": "linear-gradient(90deg, var(--vx-primary), var(--vx-primary-glow))",
                        },
                    ),
                ],
            ),
        ],
    )


def weekly_summary_card(
    icon: str, label: str, value: str, card_class: str = ""
) -> html.Div:
    """Build a weekly summary stat card.

    Args:
        icon: Emoji icon to display.
        label: Human-readable label for the metric.
        value: Formatted value string.
        card_class: Optional extra CSS class.

    Returns:
        A Dash html.Div representing the weekly summary card.
    """
    cls = f"weekly-card {card_class}".strip()
    return html.Div(
        className=cls,
        children=[
            html.Div(icon, className="stat-icon"),
            html.Div(label, className="stat-label"),
            html.Div(value, className="stat-value"),
        ],
    )


# Layout
def create_layout() -> html.Div:
    """Assemble the full VitalX dashboard layout."""
    return html.Div(
        className="container",
        children=[
            # Header
            html.Div(
                className="header",
                children=[
                    html.Div(
                        className="header-inner",
                        children=[
                            html.Div(
                                className="header-top",
                                children=[
                                    html.Div(
                                        className="app-title",
                                        children=[
                                            html.Span("VITALX"),
                                            html.Span(className="crimson-dot"),
                                        ],
                                    ),
                                    html.Div(id="current-date", className="date-badge"),
                                ],
                            ),
                            html.Div(
                                id="daily-quote",
                                className="quote",
                                children=f'"{_daily_quote()}"',
                            ),
                        ],
                    ),
                ],
            ),
            # Main content
            html.Main(
                children=[
                    # Stat Cards
                    html.Div(
                        id="stat-grid",
                        className="stat-grid",
                    ),
                    # Daily Goal Progress
                    html.Div(
                        id="goal-grid",
                        className="goal-grid",
                    ),
                    # Today Status
                    html.Div(
                        id="status-grid",
                        className="status-grid",
                    ),
                    # Entry Forms
                    html.Div(
                        className="entry-grid",
                        children=[
                            html.Div(
                                className="form-card",
                                children=[
                                    html.Div(
                                        className="form-header",
                                        children=[
                                            html.Div(
                                                "Walk Entry", className="form-title"
                                            ),
                                        ],
                                    ),
                                    html.Div(
                                        className="form-group",
                                        children=[
                                            html.Label("Location"),
                                            dcc.Input(
                                                id="walk-location",
                                                type="text",
                                                placeholder="Where did you walk?",
                                            ),
                                            html.Div(
                                                id="walk-location-error",
                                                className="error-text",
                                            ),
                                        ],
                                    ),
                                    html.Div(
                                        className="form-group",
                                        children=[
                                            html.Label("Steps"),
                                            dcc.Input(
                                                id="walk-steps",
                                                type="number",
                                                placeholder="e.g. 7500",
                                                min=0,
                                                step=1,
                                            ),
                                            html.Div(
                                                id="walk-steps-error",
                                                className="error-text",
                                            ),
                                        ],
                                    ),
                                    html.Div(
                                        className="form-group",
                                        children=[
                                            html.Label("Calories"),
                                            dcc.Input(
                                                id="walk-calories",
                                                type="number",
                                                placeholder="e.g. 300",
                                                min=0,
                                                step=1,
                                            ),
                                            html.Div(
                                                id="walk-calories-error",
                                                className="error-text",
                                            ),
                                        ],
                                    ),
                                    html.Div(
                                        className="form-group",
                                        children=[
                                            html.Label("Miles"),
                                            dcc.Input(
                                                id="walk-miles",
                                                type="number",
                                                placeholder="e.g. 4.2",
                                                min=0,
                                                step=0.1,
                                            ),
                                            html.Div(
                                                id="walk-miles-error",
                                                className="error-text",
                                            ),
                                        ],
                                    ),
                                    html.Button(
                                        "Submit Walk",
                                        id="submit-walk",
                                        n_clicks=0,
                                        className="submit-btn",
                                    ),
                                    html.Button(
                                        "Clear",
                                        id="clear-walk",
                                        n_clicks=0,
                                        className="submit-btn clear-btn",
                                    ),
                                    html.Div(
                                        id="walk-output", className="output-message"
                                    ),
                                ],
                            ),
                            html.Div(
                                className="form-card",
                                children=[
                                    html.Div(
                                        className="form-header",
                                        children=[
                                            html.Div(
                                                "Sleep Entry", className="form-title"
                                            ),
                                        ],
                                    ),
                                    html.Div(
                                        className="form-group",
                                        children=[
                                            html.Label("Hours"),
                                            dcc.Input(
                                                id="sleep-hours",
                                                type="number",
                                                placeholder="e.g. 7",
                                                min=0,
                                                step=1,
                                            ),
                                            html.Div(
                                                id="sleep-hours-error",
                                                className="error-text",
                                            ),
                                        ],
                                    ),
                                    html.Div(
                                        className="form-group",
                                        children=[
                                            html.Label("Minutes"),
                                            dcc.Input(
                                                id="sleep-minutes",
                                                type="number",
                                                placeholder="e.g. 30",
                                                min=0,
                                                step=1,
                                            ),
                                            html.Div(
                                                id="sleep-minutes-error",
                                                className="error-text",
                                            ),
                                        ],
                                    ),
                                    html.Div(
                                        className="form-group quality-toggle",
                                        children=[
                                            html.Button(
                                                "Good Sleep",
                                                id="sleep-quality-good",
                                                n_clicks=0,
                                                className="quality-btn active",
                                            ),
                                            html.Button(
                                                "Bad Sleep",
                                                id="sleep-quality-bad",
                                                n_clicks=0,
                                                className="quality-btn",
                                            ),
                                            dcc.Store(
                                                id="sleep-quality-store", data=True
                                            ),
                                        ],
                                    ),
                                    html.Button(
                                        "Submit Sleep",
                                        id="submit-sleep",
                                        n_clicks=0,
                                        className="submit-btn",
                                    ),
                                    html.Button(
                                        "Clear",
                                        id="clear-sleep",
                                        n_clicks=0,
                                        className="submit-btn clear-btn",
                                    ),
                                    html.Div(
                                        id="sleep-output", className="output-message"
                                    ),
                                ],
                            ),
                        ],
                    ),
                    # Widgets
                    html.Div(
                        className="widget-grid",
                        children=[
                            html.Div(
                                className="widget-card",
                                children=[
                                    html.Div(
                                        "Today's Weather", className="widget-title"
                                    ),
                                    html.Div(
                                        id="weather-display",
                                        children="Loading weather...",
                                    ),
                                ],
                            ),
                            html.Div(
                                className="widget-card",
                                children=[
                                    html.Div(
                                        "The Dragonborn's Journey",
                                        className="widget-title",
                                    ),
                                    html.Div(
                                        id="skyrim-display",
                                        children="Loading journey...",
                                    ),
                                ],
                            ),
                        ],
                    ),
                    # Artists of the Day
                    html.Div(
                        className="artists-section",
                        children=[
                            html.Div(
                                className="section-header",
                                children=[
                                    html.H2("Artists of the Day"),
                                    html.Div(id="artists-date", className="text-muted"),
                                ],
                            ),
                            html.Div(
                                id="artists-display",
                                className="artists-block",
                                children="Loading artists...",
                            ),
                        ],
                    ),
                    # Analytics
                    html.Div(
                        className="analytics-section",
                        children=[
                            html.Div(
                                className="section-header",
                                children=[
                                    html.H2("Analytics"),
                                    html.Div(id="last-updated", className="text-muted"),
                                ],
                            ),
                            html.Div(
                                className="chart-grid",
                                children=[
                                    html.Div(
                                        className="chart-card",
                                        children=[dcc.Graph(id="weekly-steps-chart")],
                                    ),
                                    html.Div(
                                        className="chart-card",
                                        children=[dcc.Graph(id="monthly-sleep-chart")],
                                    ),
                                    html.Div(
                                        className="chart-card",
                                        children=[dcc.Graph(id="sleep-quality-pie")],
                                    ),
                                    html.Div(
                                        className="chart-card",
                                        children=[dcc.Graph(id="location-pie")],
                                    ),
                                ],
                            ),
                        ],
                    ),
                    # Weekly Summary
                    html.Div(
                        className="weekly-summary-section",
                        children=[
                            html.Div(
                                className="section-header",
                                children=[
                                    html.H2("Weekly Summary"),
                                    html.Div(
                                        id="weekly-summary-date", className="text-muted"
                                    ),
                                ],
                            ),
                            html.Div(
                                id="weekly-summary-grid",
                                className="weekly-summary-grid",
                            ),
                        ],
                    ),
                    # History
                    html.Div(
                        className="history-card",
                        children=[
                            html.H2("Recent Entries"),
                            html.Div(id="history-table"),
                        ],
                    ),
                    # Toast container
                    html.Div(id="toast-container", className="toast-container"),
                    # Auto-refresh interval
                    dcc.Interval(
                        id="refresh-interval", interval=86400000, n_intervals=0
                    ),
                    # Toast store and dismiss timer
                    dcc.Store(id="toast-store", data=None),
                    dcc.Interval(
                        id="toast-dismiss-interval", interval=5000, n_intervals=0
                    ),
                ],
            ),
        ],
    )


app.layout = create_layout()


# Callbacks
@app.callback(
    Output("current-date", "children"),
    Input("refresh-interval", "n_intervals"),
)
def update_date(_: int) -> str:
    """Return today's date formatted for the dashboard header."""
    return datetime.now().strftime("%A, %d %B %Y")


@app.callback(
    Output("daily-quote", "children"),
    Input("refresh-interval", "n_intervals"),
)
def update_quote(_: int) -> str:
    """Return the daily quote, degrading gracefully if the quote service fails."""
    try:
        return f'"{get_random_quote()}"'
    except Exception as e:
        logger.error("Failed to load daily quote: %s", e, exc_info=True)
        return '"One step at a time, the Dragonborn walks onward."'


@app.callback(
    [
        Output("stat-grid", "children"),
        Output("status-grid", "children"),
        Output("walk-output", "children", allow_duplicate=True),
        Output("sleep-output", "children", allow_duplicate=True),
        Output("walk-output", "className", allow_duplicate=True),
        Output("sleep-output", "className", allow_duplicate=True),
    ],
    Input("refresh-interval", "n_intervals"),
    prevent_initial_call=True,
)
def refresh_stats(_: int) -> tuple[list[html.Div], list[html.Div], str, str, str, str]:
    """Refresh stat cards, status badges, and clear submission messages.

    Runs on the 30-second refresh interval. Fetches aggregated data from the
    service layer and resets the walk/sleep output message class names so
    transient status messages do not persist.
    """
    total_steps = _safe_call(get_total_steps, 0)
    total_calories = _safe_call(get_total_calories_burnt, 0)
    total_miles = _safe_call(get_total_miles_walked, "0.0")
    sleep_hours, sleep_minutes = _safe_call(get_total_sleep_time, (0, 0))
    streak = _safe_call(get_latest_streak, 0)
    days = _safe_call(get_total_days, 0)

    stats = [
        stat_card("👟", "Total Steps Walked", f"{total_steps:,}", "crimson"),
        stat_card("🍽️", "Total Calories Burnt", f"{total_calories}", "crimson"),
        stat_card("🏞️", "Total Miles Walked", total_miles, "crimson"),
        stat_card(
            "🌙", "Total Sleep Time", f"{sleep_hours}h {sleep_minutes}m", "crimson"
        ),
        stat_card("🔥", "Current Streak", f"{streak} days", "crimson", "streak-active"),
        stat_card("🌅", "Total Interaction Days", f"{days} days", "crimson"),
    ]

    walked_today = _safe_call(did_log_walk_today, False)
    slept_today = _safe_call(did_log_sleep_today, False)

    todays_steps = _safe_call(get_todays_steps, 0)

    # Compute yesterday's steps from walk history for the "not logged yet" state
    yesterdays_steps = 0
    try:
        walk_rows = get_walk_history()
        yesterday = (datetime.now().date() - timedelta(days=1)).isoformat()
        for row in walk_rows:
            row_date = str(pd.to_datetime(row["todays_date"]).date())
            if row_date == yesterday:
                yesterdays_steps += row.get("steps_walked", 0)
    except Exception:
        yesterdays_steps = 0

    fatigue = _safe_call(did_sleep_eight_hours_last_night, None)

    # Determine whether any sleep data exists at all, so we can tell the
    # difference between "no sleep data has ever been logged" and "sleep data
    # exists but the fatigue check failed (e.g. missing backend SQL file)."
    has_sleep_data = _safe_call(lambda: len(get_sleep_history()) > 0, False)

    if walked_today:
        walk_status = f"Logged Today — {todays_steps:,} steps"
        walk_detail = f"{todays_steps:,} steps"
    else:
        walk_status = "Not Logged Yet"
        walk_detail = f"Yesterday's Steps: {yesterdays_steps:,}"
    walk_badge = "logged" if walked_today else "pending"

    sleep_status = (
        f"{sleep_hours}h {sleep_minutes}m total" if slept_today else "Not Logged Yet"
    )
    sleep_badge = "logged" if slept_today else "pending"

    if fatigue is True:
        fatigue_text = "Energised! 😀"
        fatigue_class = "green"
    elif fatigue is False:
        fatigue_text = "Warning! Fatigued! 😞"
        fatigue_class = "amber"
    elif has_sleep_data:
        fatigue_text = "Unable to check sleep quality"
        fatigue_class = ""
    else:
        fatigue_text = "No sleep data"
        fatigue_class = ""

    status = [
        status_card("Walk", walk_status, walk_badge, walk_detail, ""),
        status_card("Sleep", sleep_status, sleep_badge, fatigue_text, fatigue_class),
    ]

    return stats, status, "", "", "output-message", "output-message"


@app.callback(
    Output("walk-output", "children"),
    Output("walk-location-error", "children"),
    Output("walk-steps-error", "children"),
    Output("walk-calories-error", "children"),
    Output("walk-miles-error", "children"),
    Output("walk-output", "className", allow_duplicate=True),
    Output("toast-store", "data", allow_duplicate=True),
    Input("submit-walk", "n_clicks"),
    State("walk-location", "value"),
    State("walk-steps", "value"),
    State("walk-calories", "value"),
    State("walk-miles", "value"),
    prevent_initial_call=True,
)
def submit_walk(
    n_clicks: int | None,
    location: str | None,
    steps: str | None,
    calories: str | None,
    miles: str | None,
) -> tuple[str, str, str, str, str, str, dict[str, str] | None]:
    """Handle walk form submission.

    Validates inputs, checks for duplicate today entries, persists the walk
    via the service layer, and returns a status message with the appropriate
    CSS class for visibility (success / info / error / hidden).
    """
    if not n_clicks:
        return "", "", "", "", "", "output-message", None
    if not location or not steps or not calories or miles is None:
        return (
            "Invalid input: all fields are required.",
            "",
            "",
            "",
            "",
            "output-message visible error",
            None,
        )
    try:
        if did_log_walk_today():
            return (
                "You have already logged a walk today. Return on the morrow.",
                "",
                "",
                "",
                "",
                "output-message visible info",
                None,
            )

        walk = VitalXWalk(
            steps_walked=int(steps),
            calories_burnt=int(calories),
            miles_walked=float(miles),
            walk_location=(location or "").strip(),
        )
        validate_walk(walk)
        insert_walk(walk)

        streak_valid = validate_streak(walk.steps_walked)
        if streak_valid:
            update_streak()
            msg = "Walk recorded! Streak maintained. 🔥"
        else:
            msg = "Walk recorded, but below streak threshold (6000 steps)."

        try:
            export_tables_to_spreadsheets()
            perform_daily_pg_backup()
        except Exception as backup_err:
            logger.error("Backup/export failed: %s", backup_err)

        return (
            msg,
            "",
            "",
            "",
            "",
            "output-message visible success",
            {
                "message": msg,
                "type": "success",
            },
        )

    except (ValidationError, ValueError, TypeError) as e:
        return (
            f"Invalid input: {e}",
            "",
            "",
            "",
            "",
            "output-message visible error",
            None,
        )
    except DatabaseError as e:
        return (
            f"Failed to save walk: {e}",
            "",
            "",
            "",
            "",
            "output-message visible error",
            None,
        )
    except Exception as e:  # pragma: no cover - safety net for unexpected errors
        logger.error("Unexpected error saving walk: %s", e, exc_info=True)
        return (
            "Something went wrong saving your walk.",
            "",
            "",
            "",
            "",
            "output-message visible error",
            None,
        )


@app.callback(
    Output("sleep-output", "children"),
    Output("sleep-hours-error", "children"),
    Output("sleep-minutes-error", "children"),
    Output("sleep-output", "className", allow_duplicate=True),
    Output("toast-store", "data", allow_duplicate=True),
    Input("submit-sleep", "n_clicks"),
    State("sleep-hours", "value"),
    State("sleep-minutes", "value"),
    State("sleep-quality-store", "data"),
    prevent_initial_call=True,
)
def submit_sleep(
    n_clicks: int | None,
    hours: str | None,
    minutes: str | None,
    quality: bool | None,
) -> tuple[str, str, str, str, dict[str, str] | None]:
    """Handle sleep form submission.

    Validates inputs, checks for duplicate today entries, persists the sleep
    record (with quality from the sleep-quality store) via the service layer,
    and returns a status message with the appropriate CSS class.
    """
    if not n_clicks:
        return "", "", "", "output-message", None
    if hours is None or minutes is None or quality is None:
        return (
            "Invalid input: all fields are required.",
            "",
            "",
            "output-message visible error",
            None,
        )
    try:
        if did_log_sleep_today():
            return (
                "You have already logged sleep today. Return on the morrow.",
                "",
                "",
                "output-message visible info",
                None,
            )

        sleep = VitalXSleep(
            hours_slept=int(hours),
            minutes_slept=int(minutes),
            good_sleep=bool(quality),
        )
        validate_sleep(sleep)
        insert_sleep(sleep)
        msg = f"Sleep recorded: {hours}h {minutes}m — {'Good' if quality else 'Bad'} sleep 🌙"
        return (
            msg,
            "",
            "",
            "output-message visible success",
            {
                "message": msg,
                "type": "success",
            },
        )
    except (ValidationError, ValueError, TypeError) as e:
        return f"Invalid input: {e}", "", "", "output-message visible error", None
    except DatabaseError as e:
        return (
            f"Failed to save sleep: {e}",
            "",
            "",
            "output-message visible error",
            None,
        )
    except Exception as e:  # pragma: no cover - safety net for unexpected errors
        logger.error("Unexpected error saving sleep: %s", e, exc_info=True)
        return (
            "Something went wrong saving your sleep.",
            "",
            "",
            "output-message visible error",
            None,
        )


@app.callback(
    Output("sleep-quality-store", "data"),
    Output("sleep-quality-good", "className"),
    Output("sleep-quality-bad", "className"),
    Input("sleep-quality-good", "n_clicks"),
    Input("sleep-quality-bad", "n_clicks"),
    prevent_initial_call=True,
)
def toggle_sleep_quality(
    good_clicks: int | None, bad_clicks: int | None
) -> tuple[bool, str, str]:
    """Toggle between Good Sleep and Bad Sleep selection.

    Updates the sleep-quality store and toggles CSS classes on the two
    quality buttons so the active choice is visually highlighted.
    """
    ctx = callback_context
    if not ctx.triggered:
        return True, "quality-btn active", "quality-btn"
    button_id = ctx.triggered[0]["prop_id"].split(".")[0]
    if button_id == "sleep-quality-bad":
        return False, "quality-btn", "quality-btn active bad"
    return True, "quality-btn active", "quality-btn"


@app.callback(
    Output("weather-display", "children"),
    Input("refresh-interval", "n_intervals"),
)
def update_weather(_: int) -> list[html.Div] | str:
    """Return the weather widget details, or a fallback message on failure.

    Reads today's forecast row and renders date, temperature, sunrise and
    sunset, plus rainfall and snowfall when non-zero. Degrades gracefully if
    the weather API is unavailable or returns no data.
    """
    try:
        df = get_weather_data()
        if df.empty:
            return "No weather data available."
        row = df.iloc[0]
        date_str = pd.to_datetime(row["date"]).strftime("%a, %d %b")
        min_temp = int(round(row["temperature_2m_min"]))
        max_temp = int(round(row["temperature_2m_max"]))
        sunrise = pd.to_datetime(row["sunrise"], unit="s", utc=True).strftime("%H:%M")
        sunset = pd.to_datetime(row["sunset"], unit="s", utc=True).strftime("%H:%M")
        rain = int(round(row["rain_sum"]))
        snow = int(round(row["snowfall_sum"]))

        items = [
            html.Div(
                className="weather-detail",
                children=[
                    html.Span("Date", className="weather-label"),
                    html.Span(date_str, className="weather-value"),
                ],
            ),
            html.Div(
                className="weather-detail",
                children=[
                    html.Span("Temperature", className="weather-label"),
                    html.Span(
                        f"{min_temp}°C / {max_temp}°C", className="weather-value"
                    ),
                ],
            ),
            html.Div(
                className="weather-detail",
                children=[
                    html.Span("Sunrise", className="weather-label"),
                    html.Span(sunrise, className="weather-value"),
                ],
            ),
            html.Div(
                className="weather-detail",
                children=[
                    html.Span("Sunset", className="weather-label"),
                    html.Span(sunset, className="weather-value"),
                ],
            ),
        ]
        if rain > 0:
            items.append(
                html.Div(
                    className="weather-detail",
                    children=[
                        html.Span("Rainfall", className="weather-label"),
                        html.Span(f"{rain} mm", className="weather-value"),
                    ],
                )
            )
        if snow > 0:
            items.append(
                html.Div(
                    className="weather-detail",
                    children=[
                        html.Span("Snowfall", className="weather-label"),
                        html.Span(f"{snow} cm", className="weather-value"),
                    ],
                )
            )
        return items
    except Exception as e:
        logger.error("Failed to retrieve weather: %s", e, exc_info=True)
        return f"Could not load weather: {e}"


@app.callback(
    Output("skyrim-display", "children"),
    Input("refresh-interval", "n_intervals"),
    Input("submit-walk", "n_clicks"),
)
def update_skyrim(_: int, __: int) -> list[html.Div] | str:
    """Render the Skyrim journey widget showing the current route and progress.

    Returns a fallback message if the journey state cannot be loaded.
    """
    try:
        origin, destination, remaining, loops = skyrim_journey()
        return [
            html.Div(
                f"From {origin.title()} to {destination.title()}",
                className="skyrim-route",
            ),
            html.Div(
                className="progress-container",
                children=[html.Div(className="progress-bar", id="skyrim-progress")],
            ),
            html.Div(
                className="skyrim-stats",
                children=[
                    html.Span(f"Steps remaining: {remaining:,}"),
                    html.Span(f"Loops: {loops}"),
                ],
            ),
        ]
    except Exception as e:
        logger.error("Failed to retrieve skyrim journey: %s", e, exc_info=True)
        return f"Could not load journey: {e}"


@app.callback(
    Output("artists-display", "children"),
    Output("artists-date", "children"),
    Input("refresh-interval", "n_intervals"),
)
def update_artists(_: int) -> tuple[html.Div | html.P, str]:
    """Return the artists of the day as a prominent, photo-friendly block.

    Reads the music selection file (written by the music pipeline) and renders
    up to ``ARTISTS_OF_THE_DAY_LIMIT`` artist names in large, high-contrast
    text so the dashboard can be photographed as a daily listening reminder.
    Degrades gracefully when the music file is missing or unreadable.
    """
    _safe_call(music_pipeline, None)
    artists = _safe_call(lambda: _todays_artists(ARTISTS_OF_THE_DAY_LIMIT), [])
    date_str = datetime.now().strftime("%A, %d %B %Y")

    if not artists:
        return (
            html.P(
                "No artists selected yet. Run the music pipeline to pick today's artists.",
                className="text-muted",
            ),
            date_str,
        )

    items = [html.Div(artist, className="artists-item") for artist in artists]
    return html.Div(children=items, className="artists-list"), date_str


@app.callback(
    Output("weekly-steps-chart", "figure"),
    Input("refresh-interval", "n_intervals"),
)
def update_weekly_chart(_: int) -> go.Figure:
    """Return the 7-day steps line chart for the dashboard."""
    return weekly_steps_chart()


@app.callback(
    Output("monthly-sleep-chart", "figure"),
    Input("refresh-interval", "n_intervals"),
)
def update_monthly_chart(_: int) -> go.Figure:
    """Return the 30-day sleep bar chart for the dashboard."""
    return monthly_sleep_chart()


@app.callback(
    Output("sleep-quality-pie", "figure"),
    Input("refresh-interval", "n_intervals"),
)
def update_sleep_pie(_: int) -> go.Figure:
    """Return the good/bad sleep split pie chart for the dashboard."""
    return sleep_quality_pie()


@app.callback(
    Output("location-pie", "figure"),
    Input("refresh-interval", "n_intervals"),
)
def update_location_pie(_: int) -> go.Figure:
    """Return the top walk locations pie chart for the dashboard."""
    return location_pie()


@app.callback(
    Output("history-table", "children"),
    Input("refresh-interval", "n_intervals"),
)
def update_history(_: int) -> html.Div | html.P:
    """Build the recent-entries history table from walk and sleep history.

    Fetches walk and sleep rows independently so a failure in one
    service call does not discard data from the other.
    """
    walk_rows: list = []
    sleep_rows: list = []
    try:
        walk_rows = get_walk_history()
    except Exception as e:
        logger.error("Failed to load walk history: %s", e, exc_info=True)
    try:
        sleep_rows = get_sleep_history()
    except Exception as e:
        logger.error("Failed to load sleep history: %s", e, exc_info=True)

    entries = []
    for row in walk_rows:
        entries.append(
            {
                "date": str(pd.to_datetime(row["todays_date"]).date()),
                "type": "Walk",
                "value": f"{row['steps_walked']:,} steps",
                "detail": row.get("walk_location", "—"),
            }
        )
    for row in sleep_rows:
        entries.append(
            {
                "date": str(pd.to_datetime(row["todays_date"]).date()),
                "type": "Sleep",
                "value": f"{row['hours_slept']}h {row.get('minutes_slept', 0)}m",
                "detail": "Good" if row.get("good_sleep") else "Bad",
            }
        )

    entries.sort(key=lambda x: x["date"], reverse=True)
    entries = entries[:15]

    rows_html = []
    for entry in entries:
        rows_html.append(
            html.Div(
                className="history-row",
                children=[
                    html.Span(entry["date"], className="history-cell date"),
                    html.Span(entry["type"], className="history-cell type"),
                    html.Span(entry["value"], className="history-cell value"),
                    html.Span(entry["detail"], className="history-cell detail"),
                ],
            )
        )

    if not rows_html:
        return html.P("No entries yet.", className="text-muted")

    return html.Div(
        children=[
            html.Div(
                className="history-header",
                children=[
                    html.Span("Date", className="history-cell"),
                    html.Span("Type", className="history-cell"),
                    html.Span("Value", className="history-cell"),
                    html.Span("Detail", className="history-cell"),
                ],
            ),
            *rows_html,
        ]
    )


@app.callback(
    Output("goal-grid", "children"),
    Input("refresh-interval", "n_intervals"),
)
def update_goals(_: int) -> list[html.Div]:
    """Refresh daily goal progress cards.

    Fetches today's steps and sleep from history independently and renders
    progress cards for the daily step and sleep goals. Degrades gracefully
    when the service layer is unavailable.
    """
    todays_steps = _safe_call(_todays_steps_from_history, 0)
    sleep_hours, sleep_minutes = _safe_call(_todays_sleep_from_history, (0, 0))
    sleep_total_hours = sleep_hours + round(sleep_minutes / 60, 1)

    goals = [
        goal_progress_card(
            "👟",
            "Daily Steps Goal",
            todays_steps,
            DAILY_STEP_GOAL,
            "steps",
        ),
        goal_progress_card(
            "🌙",
            "Daily Sleep Goal",
            sleep_total_hours,
            DAILY_SLEEP_GOAL_HOURS,
            "hours",
        ),
    ]
    return goals


@app.callback(
    Output("toast-container", "children"),
    Output("toast-store", "data"),
    Input("toast-store", "modified_timestamp"),
    Input("toast-dismiss-interval", "n_intervals"),
    State("toast-store", "data"),
    prevent_initial_call=True,
)
def render_toast(
    ts: int | None, _: int, data: dict | None
) -> tuple[html.Div | str, Any]:
    """Render a toast notification from the toast store and clear it.

    Displays the toast for one interval cycle, then dismisses it via the
    toast-dismiss-interval. Degrades gracefully when there is no toast to
    show.
    """
    ctx = callback_context
    if not ctx.triggered:
        return "", dash.no_update
    trigger_id = ctx.triggered[0]["prop_id"].split(".")[0]
    if trigger_id == "toast-dismiss-interval":
        return "", None
    if not data:
        return "", dash.no_update
    toast_type = data.get("type", "info")
    message = data.get("message", "")
    return (
        html.Div(
            message,
            className=f"toast {toast_type}",
        ),
        None,
    )


@app.callback(
    Output("walk-location", "value"),
    Output("walk-steps", "value"),
    Output("walk-calories", "value"),
    Output("walk-miles", "value"),
    Input("clear-walk", "n_clicks"),
    prevent_initial_call=True,
)
def clear_walk_form(n_clicks: int | None) -> tuple[str, str, str, str]:
    """Clear all walk form input fields."""
    if not n_clicks:
        return "", "", "", ""
    return "", "", "", ""


@app.callback(
    Output("sleep-hours", "value"),
    Output("sleep-minutes", "value"),
    Input("clear-sleep", "n_clicks"),
    prevent_initial_call=True,
)
def clear_sleep_form(n_clicks: int | None) -> tuple[str, str]:
    """Clear all sleep form input fields."""
    if not n_clicks:
        return "", ""
    return "", ""


@app.callback(
    Output("weekly-summary-grid", "children"),
    Input("refresh-interval", "n_intervals"),
)
def update_weekly_summary(_: int) -> list[html.Div]:
    """Refresh the weekly summary section.

    Computes average steps, average sleep, best steps, best sleep, and days
    active over the last 7 days. Fetches walk and sleep history
    independently so one failure does not discard the other's data.
    """
    summary = _safe_call(
        _weekly_summary,
        {
            "avg_steps": 0,
            "avg_sleep": 0,
            "best_steps": 0,
            "best_sleep": 0,
            "days_active": 0,
            "total_miles": 0.0,
        },
    )

    cards = [
        weekly_summary_card(
            "👟",
            "Avg Steps / Day",
            f"{summary['avg_steps']:,}",
        ),
        weekly_summary_card(
            "🌙",
            "Avg Sleep / Night",
            f"{summary['avg_sleep']}h",
        ),
        weekly_summary_card(
            "🏆",
            "Best Steps",
            f"{summary['best_steps']:,}",
        ),
        weekly_summary_card(
            "😴",
            "Best Sleep",
            f"{round(summary['best_sleep'], 1)}h",
        ),
        weekly_summary_card(
            "📅",
            "Days Active",
            f"{summary['days_active']} / 7",
        ),
        weekly_summary_card(
            "🏞️",
            "Miles Walked",
            f"{summary['total_miles']} mi",
        ),
    ]
    return cards


@app.callback(
    Output("weekly-summary-date", "children"),
    Input("refresh-interval", "n_intervals"),
)
def update_weekly_summary_date(_: int) -> str:
    """Return the date label for the weekly summary section."""
    today = datetime.now().date()
    start = today - timedelta(days=6)
    return f"{start.strftime('%d %b')} – {today.strftime('%d %b %Y')}"


def main() -> None:
    """Start the Dash development server on port 8050."""
    logger.info("Initialising VitalX Gothic Dashboard on localhost:8050")
    app.run(host="0.0.0.0", port=8050, debug=True)


if __name__ == "__main__":
    main()
