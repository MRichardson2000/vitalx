from datetime import datetime
import typer
from vitalx.exceptions import DatabaseError, ValidationError
from vitalx.service import (
    did_log_sleep_today,
    did_log_walk_today,
    get_last_seven_days_walk_data,
    get_latest_streak,
    get_total_calories_burnt,
    get_total_days,
    get_total_miles_walked,
    get_total_sleep_time,
    get_total_steps,
    insert_sleep,
    insert_walk,
)
from vitalx.vitalx import VitalXSleep, VitalXWalk

app = typer.Typer(
    help="VitalX CLI - to log your daily walk & sleep and view your health stats.",
    no_args_is_help=True,
)


def _handle_error(error: Exception) -> None:
    """Helper function for if it fails it Prints an error and exits gracefully"""
    if isinstance(error, ValidationError):
        typer.secho(f"Validation error: {error}", fg=typer.colors.RED, err=True)
    elif isinstance(error, DatabaseError):
        typer.secho(f"Database error: {error}", fg=typer.colors.RED, err=True)
    else:
        typer.secho(f"Unexpected error: {error}", fg=typer.colors.RED, err=True)
    raise typer.Exit(code=1)


@app.command()
def log_walk(
    steps: int = typer.Argument(..., help="Number of steps walked today"),
    calories: int = typer.Argument(..., help="Calories burnt on the walk"),
    miles: float = typer.Option(0.0, "--miles", "-m", help="Distance walked in miles"),
    location: str = typer.Option(
        "", "--location", "-l", help="Where you walked (e.g. a park or route name)"
    ),
) -> None:
    """Log a walk entry to the database through the cli.

    A walk is only saved if it passes validation: steps, calories and miles must
    all be greater than zero, and the location must not be blank. - details are in src.vitalx.validations
    """
    walk = VitalXWalk(
        steps_walked=steps,
        calories_burnt=calories,
        miles_walked=miles,
        walk_location=location or None,
        todays_date=datetime.now(),
    )
    try:
        insert_walk(walk)
        typer.secho(
            f"Walk logged: {steps} steps, {calories} kcal, {miles} miles"
            + (f" at {location}" if location else ""),
            fg=typer.colors.GREEN,
        )
    except (ValidationError, DatabaseError) as exc:
        _handle_error(exc)


@app.command()
def log_sleep(
    hours: int = typer.Argument(..., help="Hours slept last night"),
    minutes: int = typer.Argument(..., help="Additional minutes slept"),
    good_sleep: bool = typer.Option(
        True, "--good-sleep/--bad-sleep", help="Whether it was a good night's sleep"
    ),
) -> None:
    """Log a sleep entry to the database through the cli.

    Hours and minutes must both be greater than zero to pass validation. - details are in the validation file
    """
    sleep = VitalXSleep(
        hours_slept=hours,
        minutes_slept=minutes,
        good_sleep=good_sleep,
        todays_date=datetime.now(),
    )
    try:
        insert_sleep(sleep)
        quality = "good" if good_sleep else "bad"
        typer.secho(
            f"Sleep logged: {hours}h {minutes}m ({quality} sleep)",
            fg=typer.colors.GREEN,
        )
    except (ValidationError, DatabaseError) as exc:
        _handle_error(exc)


@app.command()
def summary() -> None:
    """Preview all stats"""
    try:
        total_steps = get_total_steps()
        total_sleep_hours, total_sleep_minutes = get_total_sleep_time()
        total_calories = get_total_calories_burnt()
        total_miles = get_total_miles_walked()
        total_days = get_total_days()
        streak = get_latest_streak()

        typer.echo("=== VitalX Summary ===")
        typer.echo(f"Total days logged:        {total_days}")
        typer.echo(f"Total steps walked:       {total_steps:,}")
        typer.echo(f"Total calories burnt:     {total_calories:,}")
        typer.echo(f"Total miles walked:       {total_miles}")
        typer.echo(
            f"Total time slept:         {total_sleep_hours}h {total_sleep_minutes}m"
        )
        typer.echo(
            f"Current streak:           {streak} day{'s' if streak != 1 else ''}"
        )
    except DatabaseError as exc:
        _handle_error(exc)


@app.command()
def walk_summary(
    days: int = typer.Option(
        7, "--days", "-d", help="Number of previous days to include in the summary"
    ),
) -> None:
    """Shows a summary of recent walk stats."""
    try:
        typer.echo(f"=== Walk summary (last {days} days) ===")
        walk_data = get_last_seven_days_walk_data(days=days)
        if not walk_data:
            typer.secho("No walk data found.", fg=typer.colors.YELLOW)
            return
        steps_walked = [row["steps_walked"] for row in walk_data]
        calories_burnt = [row["calories_burnt"] for row in walk_data]
        miles_walked = [row["miles_walked"] for row in walk_data]
        typer.echo(f"Entries:        {len(walk_data)}")
        typer.echo(f"Average steps:  {int(sum(steps_walked) / len(steps_walked)):,}")
        typer.echo(
            f"Average calories: {int(sum(calories_burnt) / len(calories_burnt)):,}"
        )
        typer.echo(
            f"Average miles:  {float(sum(miles_walked) / len(miles_walked)):.1f}"
        )
    except DatabaseError as exc:
        _handle_error(exc)


@app.command()
def status() -> None:
    """Check whether you've logged today's walk and sleep yet."""
    try:
        walked = did_log_walk_today()
        slept = did_log_sleep_today()
        typer.echo("=== Today's logging status ===")
        typer.echo(f"Walk logged today:  {'Yes' if walked else 'No'}")
        typer.echo(f"Sleep logged today: {'Yes' if slept else 'No'}")
    except DatabaseError as exc:
        _handle_error(exc)


if __name__ == "__main__":
    app()
