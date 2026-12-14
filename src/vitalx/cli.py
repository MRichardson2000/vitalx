import typer
from enum import Enum
from src.vitalx.service import get_last_seven_days_walk_data


app = typer.Typer(help="Vitalx CLI - Manage your walk and sleep data.")


class SleepQualityOptions(str, Enum):
    good = True
    bad = False


@app.command()
def session():
    "VitalX CLI Session"
    while True:
        typer.echo("Welcome to Vitalx! Choose an option")
        typer.echo("1. Walk Summary")
        typer.echo("2. Exit")
        choice = typer.prompt("Choose one of the above options")
        if choice == 1:
            walk_summary()
        elif choice == 2:
            typer.Abort


@app.command()
def walk_summary(
    days: int = typer.Option(
        7, help="Number of previous days to include in the summary"
    ),
):
    "Show a summary of recent walk and sleep stats"
    typer.echo(f"Fetching analytics for the last {days} days ...")
    walk_data_seven_days = get_last_seven_days_walk_data()
    steps_walked = []
    calories_burnt = []
    miles_walked = []
    for x in walk_data_seven_days:
        steps_walked.append(x["steps_walked"])
        calories_burnt.append(x["calories_burnt"])
        miles_walked.append(x["miles_walked"])
    typer.echo(f"Average Steps Walked: {int(sum(steps_walked) / len(steps_walked))}")
    typer.echo(
        f"Average Calories Burnt: {int(sum(calories_burnt) / len(calories_burnt))}"
    )
    typer.echo(f"Average miles walked: {float(sum(miles_walked) / len(miles_walked))}")


# @app.command()
# def log_walk(
#     steps: int = typer.Argument(..., help="Number of steps walked"),
#     # cals
#     miles_walked: float = typer.Option(0.0, "--miles", "-d", help="Distance in miles"),
# ):
#     "Log a walk session"
#     typer.echo(f"Logging Walk: {steps} steps / ****")
#     # plug in logic to save to database here
#     typer.secho("Successfully logged walk!", fg=typer.colors.GREEN)


# @app.command()
# def log_sleep(quality: SleepQualityOptions = SleepQualityOptions.good):
#     typer.echo(f"Logging sleep with quality: {quality.value}")


if __name__ == "__main__":
    print("--- App is starting! ---")
    print("--- Welcome to VitalX ---")
    app()
