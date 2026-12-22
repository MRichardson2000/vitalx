from datetime import date
from unittest.mock import MagicMock
import plistlib
import pytest
from api.music import music


def _write_library_xml(path, tracks):
    plist = {"Tracks": tracks}
    with open(path, "wb") as f:
        plistlib.dump(plist, f)


@pytest.fixture
def music_files(tmp_path, monkeypatch):
    xml_path = tmp_path / "Library.xml"
    json_path = tmp_path / "selected_music.json"
    last_picked_path = tmp_path / ".last_picked"
    monkeypatch.setattr(music, "MUSIC_XML", xml_path)
    monkeypatch.setattr(music, "SELECTED_MUSIC_JSON", json_path)
    monkeypatch.setattr(music, "LAST_PICKED_FILE", last_picked_path)
    return xml_path, json_path, last_picked_path


class TestReadMusicXml:
    def test_read_music_xml_returns_plist_dict(self, music_files, tmp_path):
        xml_path, _, _ = music_files
        _write_library_xml(
            xml_path,
            {
                "1": {"Track ID": 1, "Name": "Gravedigger", "Artist": "Architects"},
            },
        )
        result = music.read_music_xml()
        assert isinstance(result, dict)
        assert result["Tracks"]["1"]["Artist"] == "Architects"


class TestViewArtists:
    def test_view_artists_returns_sorted_unique_artists(self, music_files, tmp_path):
        xml_path, _, _ = music_files
        _write_library_xml(
            xml_path,
            {
                "1": {"Track ID": 1, "Name": "Song A", "Artist": "Architects"},
                "2": {"Track ID": 2, "Name": "Song B", "Artist": "Architects"},
                "3": {"Track ID": 3, "Name": "Song C", "Artist": "Of Mice & Men"},
                "4": {"Track ID": 4, "Name": "Song D", "Artist": "A & B"},
                "5": {"Track ID": 5, "Name": "Song E"},  # no Artist key
                "6": {
                    "Track ID": 6,
                    "Name": "Song F",
                    "Artist": "Of Mice & Men & Friends",
                },
            },
        )
        result = music.view_artists()
        # "Of Mice & Men" is normalised, "&" artists are excluded, duplicates removed, sorted
        assert result == ["Architects", "Of Mice & Men"]

    def test_view_artists_empty_tracks(self, music_files, tmp_path):
        xml_path, _, _ = music_files
        _write_library_xml(xml_path, {})
        assert music.view_artists() == []


class TestViewArtistSelections:
    def test_view_artist_selections_returns_list_when_file_exists(
        self, music_files, tmp_path
    ):
        _, json_path, _ = music_files
        json_path.write_text('[{"artist": "Architects"}, {"artist": "Spiritbox"}]')
        result = music.view_artist_selections()
        assert result == [{"artist": "Architects"}, {"artist": "Spiritbox"}]

    def test_view_artist_selections_returns_none_when_missing(self, music_files):
        _, json_path, _ = music_files
        if json_path.exists():
            json_path.unlink()
        assert music.view_artist_selections() is None


class TestClearJson:
    def test_clear_json_removes_file_when_all_artists_selected(
        self, music_files, tmp_path
    ):
        xml_path, json_path, _ = music_files
        json_path.write_text('[{"artist": "Architects"}]')
        _write_library_xml(
            xml_path,
            {"1": {"Track ID": 1, "Name": "Song A", "Artist": "Architects"}},
        )
        music.clear_json()
        assert not json_path.exists()

    def test_clear_json_keeps_file_when_not_all_artists_selected(
        self, music_files, tmp_path
    ):
        xml_path, json_path, _ = music_files
        json_path.write_text('[{"artist": "Architects"}]')
        _write_library_xml(
            xml_path,
            {
                "1": {"Track ID": 1, "Name": "Song A", "Artist": "Architects"},
                "2": {"Track ID": 2, "Name": "Song B", "Artist": "Spiritbox"},
            },
        )
        music.clear_json()
        assert json_path.exists()

    def test_clear_json_does_nothing_when_no_selections(self, music_files, tmp_path):
        xml_path, json_path, _ = music_files
        _write_library_xml(
            xml_path,
            {"1": {"Track ID": 1, "Name": "Song A", "Artist": "Architects"}},
        )
        music.clear_json()
        assert not json_path.exists()


class TestPickUniqueNArtists:
    def test_pick_returns_n_unique_available_artists(self, music_files, tmp_path):
        xml_path, json_path, _ = music_files
        json_path.write_text('[{"artist": "Already Heard"}]')
        _write_library_xml(
            xml_path,
            {
                "1": {"Track ID": 1, "Name": "A", "Artist": "Architects"},
                "2": {"Track ID": 2, "Name": "B", "Artist": "Spiritbox"},
                "3": {"Track ID": 3, "Name": "C", "Artist": "Loathe"},
            },
        )
        result = music.pick_unique_n_artists(n=2)
        assert len(result) == 2
        assert len(set(result)) == 2
        assert "Already Heard" not in result
        assert set(result) <= {"Architects", "Spiritbox", "Loathe"}

    def test_pick_returns_all_available_when_n_exceeds_available(
        self, music_files, tmp_path
    ):
        xml_path, json_path, _ = music_files
        json_path.write_text("[]")
        _write_library_xml(
            xml_path,
            {
                "1": {"Track ID": 1, "Name": "A", "Artist": "Architects"},
                "2": {"Track ID": 2, "Name": "B", "Artist": "Spiritbox"},
            },
        )
        result = music.pick_unique_n_artists(n=10)
        assert set(result) == {"Architects", "Spiritbox"}

    def test_pick_returns_empty_when_no_artists_available(self, music_files, tmp_path):
        xml_path, json_path, _ = music_files
        json_path.write_text('[{"artist": "Architects"}, {"artist": "Spiritbox"}]')
        _write_library_xml(
            xml_path,
            {
                "1": {"Track ID": 1, "Name": "A", "Artist": "Architects"},
                "2": {"Track ID": 2, "Name": "B", "Artist": "Spiritbox"},
            },
        )


class TestStoreArtistSelections:
    def test_store_artist_selections_writes_json(self, music_files, tmp_path):
        _, json_path, _ = music_files
        json_path.write_text('[{"artist": "Existing"}]')
        music.store_artist_selections(["Architects", "Spiritbox"])
        import json

        data = json.loads(json_path.read_text())
        assert data == [
            {"artist": "Existing"},
            {"artist": "Architects"},
            {"artist": "Spiritbox"},
        ]

    def test_store_artist_selections_creates_file_when_missing(
        self, music_files, tmp_path
    ):
        _, json_path, _ = music_files
        if json_path.exists():
            json_path.unlink()
        music.store_artist_selections(["Architects"])
        import json

        data = json.loads(json_path.read_text())
        assert data == [{"artist": "Architects"}]


class TestLastPickedDate:
    def test_last_picked_date_returns_date_when_file_exists(
        self, music_files, tmp_path
    ):
        _, _, last_picked_path = music_files
        last_picked_path.write_text("2026-12-20")
        assert music._last_picked_date() == date(2026, 12, 20)

    def test_last_picked_date_returns_none_when_missing(self, music_files):
        _, _, last_picked_path = music_files
        if last_picked_path.exists():
            last_picked_path.unlink()
        assert music._last_picked_date() is None


class TestMarkPickedToday:
    def test_mark_picked_today_writes_todays_date(self, music_files, tmp_path):
        _, _, last_picked_path = music_files
        music._mark_picked_today()
        assert last_picked_path.read_text() == date.today().isoformat()


class TestMusicPipeline:
    def test_pipeline_returns_early_when_already_picked_today(
        self, music_files, tmp_path, monkeypatch
    ):
        _, _, last_picked_path = music_files
        last_picked_path.write_text(date.today().isoformat())
        mock_clear = MagicMock()
        mock_store = MagicMock()
        monkeypatch.setattr(music, "clear_json", mock_clear)
        monkeypatch.setattr(music, "store_artist_selections", mock_store)
        mock_print = MagicMock()
        monkeypatch.setattr("builtins.print", mock_print)
        music.music_pipeline()
        mock_clear.assert_not_called()
        mock_store.assert_not_called()
        mock_print.assert_called_once()

    def test_pipeline_picks_and_stores_artists(
        self, music_files, tmp_path, monkeypatch
    ):
        xml_path, json_path, last_picked_path = music_files
        last_picked_path.write_text("2026-12-20")  # not today
        _write_library_xml(
            xml_path,
            {
                "1": {"Track ID": 1, "Name": "A", "Artist": "Architects"},
                "2": {"Track ID": 2, "Name": "B", "Artist": "Spiritbox"},
            },
        )
        mock_store = MagicMock()
        mock_mark = MagicMock()
        mock_print = MagicMock()
        monkeypatch.setattr(music, "store_artist_selections", mock_store)
        monkeypatch.setattr(music, "_mark_picked_today", mock_mark)
        monkeypatch.setattr("builtins.print", mock_print)
        music.music_pipeline()
        mock_store.assert_called_once()
        mock_mark.assert_called_once()
        assert "Selected" in mock_print.call_args[0][0]

    def test_pipeline_marks_today_when_no_artists_available(
        self, music_files, tmp_path, monkeypatch
    ):
        xml_path, json_path, last_picked_path = music_files
        last_picked_path.write_text("2026-12-20")
        json_path.write_text('[{"artist": "Architects"}, {"artist": "Spiritbox"}]')
        _write_library_xml(
            xml_path,
            {
                "1": {"Track ID": 1, "Name": "A", "Artist": "Architects"},
                "2": {"Track ID": 2, "Name": "B", "Artist": "Spiritbox"},
            },
        )
        mock_mark = MagicMock()
        mock_print = MagicMock()
        monkeypatch.setattr(music, "_mark_picked_today", mock_mark)
        monkeypatch.setattr("builtins.print", mock_print)
        music.music_pipeline()
        mock_mark.assert_called_once()
        mock_print.assert_called_once()

    def test_main_runs_pipeline(self, music_files, monkeypatch):
        xml_path, _, _ = music_files
        _write_library_xml(xml_path, {})
        mock_pipeline = MagicMock()
        monkeypatch.setattr(music, "music_pipeline", mock_pipeline)
        music.main()
        mock_pipeline.assert_called_once()

        assert music.pick_unique_n_artists() == []
