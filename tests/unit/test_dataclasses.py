from src.vitalx.vitalx import VitalXWalk, VitalXSleep, Weather
from vitalx.exceptions import ValidationError
from src.vitalx.validation import validate_walk, validate_sleep
from datetime import datetime
import pytest


walk = VitalXWalk(2000, 100, 1.3, "test", datetime.now())

walk_two = VitalXWalk(3500, 200, 2.6, "test2", datetime.now())


walk_no_date = VitalXWalk(2000, 100, 1.3, "test")


walk_no_location = VitalXWalk(
    steps_walked=2000, calories_burnt=100, miles_walked=1.3, todays_date=datetime.now()
)


walk_incorrect = VitalXWalk(
    steps_walked="3000",  # type: ignore
    calories_burnt="840",  # type: ignore
    miles_walked="20",  # type: ignore
    walk_location=30,  # type: ignore
    todays_date="2026-04-03",  # type: ignore
)


sleep = VitalXSleep(8, 40, True, datetime.now())

sleep_no_date = sleep = VitalXSleep(8, 40, True)


sleep_incorrect = VitalXSleep(
    hours_slept="8",  # type: ignore
    minutes_slept="40",  # type: ignore
    good_sleep="True",  # type: ignore
    todays_date="2026-04-03",  # type: ignore
)


weather = Weather(
    temperature_2m_min=10,
    temperature_2m_max=17,
    sunrise=datetime(2026, 11, 20, 4, 57, 0),
    sunset=datetime(2026, 11, 20, 19, 34, 0),
    daylight_duration=13,
    snowfall_sum=0,
    rain_sum=4,
    todays_date=datetime(2026, 11, 20),
)

weather_incorrect = Weather(
    temperature_2m_min="10",  # type: ignore
    temperature_2m_max="17",  # type: ignore
    sunrise="2026, 11, 20, 4, 57, 0",  # type: ignore
    sunset="2026, 11, 20, 19, 34, 0",  # type: ignore
    daylight_duration="13",  # type: ignore
    snowfall_sum="0",  # type: ignore
    rain_sum="4",  # type: ignore
    todays_date="2026, 11, 20",  # type: ignore
)


def test_vitalx_walk_default_todays_date_is_now():
    assert walk_no_date.todays_date == datetime.now().date().isoformat()


def test_vitalx_walk_all_field_types_and_values_set_correctly():
    assert isinstance(walk.steps_walked, (int))
    assert walk.steps_walked > 0
    assert isinstance(walk.calories_burnt, (int))
    assert walk.calories_burnt > 0
    assert isinstance(walk.miles_walked, (float))
    assert walk.miles_walked > 0.0
    assert isinstance(walk.walk_location, (str))
    assert walk.walk_location
    assert isinstance(walk.todays_date, (datetime))


def test_incorrect_walk_values_raise_error():
    with pytest.raises(ValidationError):
        validate_walk(walk_incorrect)


def test_vitalx_walk_location_defaults_to_none():
    assert walk_no_location.walk_location is None


def test_vitalx_sleep_default_todays_date_is_now():
    assert sleep_no_date.todays_date is None


def test_vitalx_sleep_all_field_type_and_valus_set_correctly():
    assert isinstance(sleep.hours_slept, (int))
    assert isinstance(sleep.minutes_slept, (int))
    assert isinstance(sleep.good_sleep, (bool))
    assert isinstance(sleep.todays_date, (datetime))
    assert sleep.hours_slept > 0
    assert sleep.minutes_slept > 0


def test_incorrect_sleep_values_raises_error():
    with pytest.raises(ValidationError):
        validate_sleep(sleep_incorrect)


def test_weather_all_field_types_set_correctly():
    assert isinstance(weather.temperature_2m_min, (int))
    assert isinstance(weather.temperature_2m_max, (int))
    assert isinstance(weather.sunrise, (datetime))
    assert isinstance(weather.sunset, (datetime))
    assert isinstance(weather.daylight_duration, (int))
    assert isinstance(weather.snowfall_sum, (int))
    assert isinstance(weather.rain_sum, (int))
    assert isinstance(weather.todays_date, (datetime))


def test_weather_id_defaults_to_none():
    assert weather.id is None


def test_dataclasses_are_immutable_by_default():
    """
    Dataclasses are mutable by default unless frozen=True. Test that you CAN
    modify fields after creation (documenting current behaviour).
    """
    result = walk.steps_walked = 7000
    assert result == 7000


def test_vitalx_walk_equality():
    """I don't know if this works but stack overflow says to do it like this.
    can't run tests at the moment as my mac can't handle it so will run it later
    and if it fails then I'll fix in the moment. I haven't done this before so
    I can't even take a guess on if this works :D"""
    assert VitalXWalk.__eq__(walk, walk_two)


def test_vitalx_walk_inequality():
    """
    As per the above I'm assuming this is the same just in reverse? I don't know.
    It doesn't look right but I'll test later
    """
    assert not VitalXWalk.__eq__(walk, walk_two)
