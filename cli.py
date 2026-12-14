# import typer
# from enum import Enum

# """
# Need to update readme with usage instructions once it's finished but boiler plate will be something like this
# python -m vitalx.cli --help
# python -m vitalx.cli summary --days 14
# python -m vitalx.cli log-walk 5000 -d 3.5
# """


# class SleepQualityOptions(str, Enum):
#     good = True
#     bad = False


# app = typer.Typer(help="Vitalx CLI - Manage your walk and sleep data.")


# @app.command()
# def summary(
#     days: int = typer.Option(
#         7, help="Number of previous days to include in the summary"
#     ),
# ):
#     "Show a summary of recent walk and sleep stats"
#     typer.echo(f"Fetching analytics for the last {days} days ...")
#     # need to plug in logic here later
#     typer.echo(f"Walk Average: {x} | Sleep Average {x}")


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


# if __name__ == "__main__":
#     print("--- App is starting! ---")
#     print("--- Welcome to VitalX ---")
#     app()
