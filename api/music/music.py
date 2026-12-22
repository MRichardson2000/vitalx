import plistlib
import os
import random
from datetime import date
from typing import Any
import json
from vitalx.utils import MUSIC_XML, SELECTED_MUSIC_JSON, LAST_PICKED_FILE

#############################################################################################
# If any changes are made to the library, a fresh export needs to be taken and uploaded!    #
#############################################################################################

# the pipeline only runs once per day (morning) and doesn't re-pick until the next day.


def _last_picked_date() -> date | None:
    """Return the date artists were last picked, or None if never picked."""
    if LAST_PICKED_FILE.exists():
        with open(LAST_PICKED_FILE, "r") as f:
            return date.fromisoformat(f.read().strip())


def _mark_picked_today() -> None:
    """Record today's date as the last pick date."""
    with open(LAST_PICKED_FILE, "w") as f:
        f.write(date.today().isoformat())


def read_music_xml() -> dict[str, Any]:
    """Reads the XML library export"""
    with open(MUSIC_XML, "rb") as f:
        plist = plistlib.load(f)
        return plist


def view_artists() -> list[str]:
    """Views all artists in the library export"""
    artists: set[str] = set()
    tracks = read_music_xml().get("Tracks", {})
    for v in tracks.values():
        artist = v.get("Artist")
        OMAM = "Of Mice & Men"
        if artist and OMAM in artist:
            artists.add(OMAM)
        if artist and "&" not in artist:
            artists.add(artist)
    return sorted(artists)


def view_artist_selections() -> list[dict[str, str]] | None:
    """Views all the previously selected artists"""
    music_json = SELECTED_MUSIC_JSON
    if music_json.exists():
        with open(music_json, "r") as f:
            return json.load(f)


def clear_json() -> None:
    """
    If the length of all artists in the xml == the selected artists
    It will clear the json and recreate it so it starts fresh.
    This ensures that I eventually listen to everything in my music library
    instead of replaying currents and lorna shore every day :D
    """
    all_artists = view_artists()
    selected_artists = view_artist_selections()
    if selected_artists:
        selected_names = [entry["artist"] for entry in selected_artists]
        if len(all_artists) == len(selected_names):
            os.remove(SELECTED_MUSIC_JSON)


def pick_unique_n_artists(n: int = 3) -> list[str]:
    """
    I've set the default value to 3, this may be too much so I'll control in the function params to make life easier
    we pull all artists and all previously selected artists and then we return a random sample ensuring that we always
    listen to everything in the apple music library before it resets.
    """
    all_artists = view_artists()
    viewed_artists = view_artist_selections() or []
    already_selected = {artist["artist"] for artist in viewed_artists}
    available_artists = [a for a in all_artists if a not in already_selected]
    if not available_artists:
        return []
    count = min(n, len(available_artists))
    return random.sample(available_artists, count)


def store_artist_selections(artists: list[str]) -> None:
    """This is the function that writes into the json file to record artists listened to"""
    viewed_artists = view_artist_selections() or []
    for artist in artists:
        viewed_artists.append({"artist": artist})
    with open(SELECTED_MUSIC_JSON, "w") as f:
        json.dump(viewed_artists, f, indent=4)


def music_pipeline() -> None:
    """
    Only pick artists once per day. If we've already picked this morning,
    don't re-run until the next day.
    """
    if _last_picked_date() == date.today():
        print("Artists already picked today. Will refresh tomorrow.")
        return
    clear_json()
    artists = pick_unique_n_artists()
    if not artists:
        print(
            "All artists have been selected. On next run it will create the file fresh"
        )
        _mark_picked_today()
        return
    store_artist_selections(artists)
    _mark_picked_today()
    print(f"Selected {len(artists)} artists for today: {artists}")


def main() -> None:
    music_pipeline()


if __name__ == "__main__":
    main()
