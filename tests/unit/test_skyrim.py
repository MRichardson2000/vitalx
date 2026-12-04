from unittest.mock import patch
import json
from datetime import datetime, timedelta
import pytest
from vitalx.utils import DEFAULT_STATE
from skyrim.skyrim import (
    SKYRIM_CITIES,
    STATE_FILE,
    load_state,
    save_state,
    skyrim_journey,
)


@pytest.fixture
def temp_file(tmp_path, monkeypatch):
    state_file = tmp_path / "state.json"
    monkeypatch.setattr(STATE_FILE, state_file)
    return state_file


def test_load_state_returns_default_when_file_missing(temp_file):
    state = load_state()
    assert state == {
        "id_count": 0,
        "steps": 0,
        "last_checked_date": None,
        "last_todays_steps": 0,
        "loop_times": 0,
    }


def test_load_state_returns_saved_state(temp_file):
    """
    this confused me so im gonna explain it for when I come back to this
    We establish our state for the test
    Then we use our pytest fixture which establishes a test temp file
    we write the state to this temp file
    then when we load the state, it replaces the live state file with our test file
    Then we assert that the contents were written in correctly and it matches the state we defined
    """
    state = {
        "id_count": 3,
        "steps": 37614,
        "last_checked_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "last_todays_steps": 7320,
        "loop_times": 4,
    }
    temp_file.write_text(json.dumps(state))
    live_state = load_state()
    assert live_state == state


def test_load_state_handles_corrupted_json(temp_file):
    temp_file.write_text("invalid_json_data_text")
    state = load_state()
    assert state == DEFAULT_STATE


def test_save_state_writes_valid_json(temp_file):
    state = {
        "id_count": 3,
        "steps": 37614,
        "last_checked_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "last_todays_steps": 7320,
        "loop_times": 4,
    }
    temp_file.write_text(json.dumps(state))
    valid_json = save_state(state)
    assert isinstance(valid_json, json)


@patch("src.vitalx.service.get_todays_steps")
@patch("skyrim.load_state")
@patch("skyrim.save_state")
def test_skyrim_journey_returns_tuple_of_four(mock_save, mock_load, mock_steps):
    """
    this confused me so i'm going to write an explanation
    so the patch decorator is patching the live functions with mock ones.
    mock_save is actually used even though it's not showing as being called
    This is because it's called inside the skyrim journey function so when the code
    is running for this part it intercepts it and mocks the functionality. Without it,
    it would call the live function which we don't want in a test
    """
    mock_steps.return_value = 5000
    mock_load.return_value = {"steps": 1000, "loop_times": 1}
    journey = skyrim_journey()
    assert isinstance(journey, tuple)
    assert len(journey) == 4
    assert isinstance(journey[0], str)
    assert isinstance(journey[1], str)
    assert isinstance(journey[2], int)
    assert isinstance(journey[3], int)


# Below is how I did this initially but it's an integration test not a unit test.
# keeping this for now as I may need for the integrations. i'll remove later
# get_total_steps = 1000
# state = {
#     "id_count": 3,
#     "steps": 3000,
#     "last_checked_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
#     "last_todays_steps": get_total_steps,
#     "loop_times": 4,
# }
# temp_file.write_text(json.dumps(state))
# save_state(state)
# journey = skyrim_journey()
# assert isinstance(journey, tuple)
# assert journey == ("solitude", "morthal", 21000, 4)


@patch("skyrim.load_state")
@patch("skyrim.save_state")
@patch("src.vitalx.service.get_todays_steps")
def test_skyrim_journey_advances_city_when_steps_sufficient(
    mock_save, mock_load, mock_steps
):
    state = {
        "id_count": 0,
        "steps": 21000,
        "last_checked_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "last_todays_steps": 5000,
        "loop_times": 4,
    }
    mock_load.return_value = state
    mock_steps.return_value = 3000
    skyrim_journey()
    origin, destination, _, _ = skyrim_journey()
    assert origin == "falkreath"
    assert destination == "markarth"


@patch("skyrim.load_state")
@patch("skyrim.save_state")
@patch("src.vitalx.service.get_todays_steps")
def test_skyrim_journey_loops_back_to_whiterun(mock_save, mock_load, mock_steps):
    state = {
        "id_count": 8,
        "steps": 41000,
        "last_checked_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "last_todays_steps": 5000,
        "loop_times": 4,
    }
    mock_load.return_value = state
    mock_steps.return_value = 7000
    o, d, sr, l = skyrim_journey()
    assert o == "whiterun"
    assert d == "falkreath"
    assert l == 5
    saved_state = mock_save.call_args[0][0]
    assert saved_state["id_count"] == 0
    assert saved_state["loop_times"] == 5


@patch("skyrim.load_state")
@patch("skyrim.save_state")
@patch("src.vitalx.service.get_todays_steps")
def test_skyrim_journey_saves_state(mock_save, mock_load, mock_steps):
    mock_load.return_value = {
        "id_count": 0,
        "steps": 1000,
        "last_checked_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "last_todays_steps": 0,
        "loop_times": 0,
    }
    mock_steps.return_value = 500
    skyrim_journey()
    mock_save.assert_called_once()
    saved_argumment = mock_save.call_args[0][0]
    assert "steps" in saved_argumment


@patch("src.vitalx.service.get_todays_steps")
@patch("skyrim.load_state")
@patch("skyrim.save_state")
def test_skyrim_journey_today_vs_yesterday_steps(mock_save, mock_load, mock_steps):
    yesterday = (datetime.now().date() - timedelta(days=1)).isoformat()
    state = {
        "id_count": 0,
        "steps": 1000,
        "last_checked_date": yesterday,
        "last_todays_steps": 5000,
        "loop_times": 4,
    }
    mock_load.return_value = state
    mock_steps.return_value = 7000
    skyrim_journey()
    saved_state = mock_save.call_args[0][0]
    assert saved_state["steps"] == 8000


def test_skyrm_cities_has_nine_entries():
    """
    In this case the length of this dict is always gonna be 9
    so if it's ever not 9 it's important that this flags an error
    """
    assert len(SKYRIM_CITIES) == 9


@patch("src.vitalx.service.get_todays_steps")
@patch("skyrim.load_state")
@patch("skyrim.save_state")
def test_skyrim_journey_origin_and_destination_are_strings(
    ock_save, mock_load, mock_steps
):
    mock_steps.return_value = 5000
    mock_load.return_value = {"steps": 1000, "loop_times": 1}
    o, d, _, _ = skyrim_journey()
    assert isinstance(o, str)
    assert isinstance(d, str)
