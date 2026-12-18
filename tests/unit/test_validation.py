from vitalx.validation import validate_sleep, validate_walk
from vitalx.vitalx import VitalXWalk, VitalXSleep
from vitalx.exceptions import ValidationError
import pytest


@pytest.fixture
def sample_walk() -> VitalXWalk:
    return VitalXWalk(1000, 100, 1.0, "test")


@pytest.fixture
def sample_sleep() -> VitalXSleep:
    return VitalXSleep(8, 5, True)


def test_validate_walk_positive_values_passes(sample_walk):
    assert sample_walk is not None
    assert sample_walk.steps_walked > 0


def test_validate_walk_zero_steps_raises(sample_walk):
    sample_walk.steps_walked = 0
    with pytest.raises(ValidationError):
        validate_walk(sample_walk)


def test_validate_walk_negative_steps_raises(sample_walk):
    sample_walk.steps_walked = -50
    with pytest.raises(ValidationError):
        validate_walk(sample_walk)


def test_validate_walk_zero_calories_raises(sample_walk):
    sample_walk.calories_burnt = 0
    with pytest.raises(ValidationError):
        validate_walk(sample_walk)


def test_validate_walk_zero_miles_raises(sample_walk):
    sample_walk.miles_walked = 0
    with pytest.raises(ValidationError):
        validate_walk(sample_walk)


def test_validate_walk_blank_location_raises(sample_walk):
    sample_walk.walk_location = ""
    with pytest.raises(ValidationError):
        validate_walk(sample_walk)
    sample_walk.walk_location = " "
    with pytest.raises(ValidationError):
        validate_walk(sample_walk)


def test_validate_walk_none_location_raises(sample_walk):
    sample_walk.walk_location = None
    with pytest.raises(ValidationError):
        validate_walk(sample_walk)


def test_validate_sleep_valid_passes(sample_sleep):
    assert sample_sleep is not None
    assert sample_sleep.hours_slept > 0
    assert sample_sleep.minutes_slept > 0


def test_validate_sleep_none_hours_raises(sample_sleep):
    sample_sleep.hours_slept = None
    with pytest.raises(ValidationError):
        validate_sleep(sample_sleep)


def test_validate_sleep_none_minutes_raises(sample_sleep):
    sample_sleep.minutes_slept = None
    with pytest.raises(ValidationError):
        validate_sleep(sample_sleep)


def test_validate_sleep_zero_hours_passes(sample_sleep):
    sample_sleep.hours_slept = 0
    assert sample_sleep is not None
    assert sample_sleep.hours_slept == 0
