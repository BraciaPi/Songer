from pathlib import Path

import pytest

from songer.models import Song, YearCheck
from songer.songlist import SongListError, read_songs, write_songs

SONG: Song = Song("Zażółć; \"gęślą\"", "Łąka", 1984, None, YearCheck.NOT_FOUND, "https://open.spotify.com/track/a")


def test_round_trip_keeps_polish_text_and_separators(tmp_path: Path) -> None:
    path: Path = tmp_path / "songs.csv"
    write_songs(path, [SONG])
    assert read_songs(path) == [SONG]


def test_write_never_overwrites(tmp_path: Path) -> None:
    path: Path = tmp_path / "songs.csv"
    path.write_text("my edits", encoding="utf-8")
    with pytest.raises(SongListError, match="already exists"):
        write_songs(path, [SONG])
    assert path.read_text(encoding="utf-8") == "my edits"


@pytest.mark.parametrize(
    ("content", "message"),
    [
        ("title;artist\n", "lacks columns"),
        ("title;artist;year;musicbrainz_year;check;url\nA;B;soon;;;u\n", "Line 2"),
        ("title;artist;year;musicbrainz_year;check;url\n;B;1990;;;u\n", "'title' is empty"),
    ],
)
def test_read_reports_bad_files(tmp_path: Path, content: str, message: str) -> None:
    path: Path = tmp_path / "songs.csv"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(SongListError, match=message):
        read_songs(path)


def test_read_reports_wrong_encoding(tmp_path: Path) -> None:
    path: Path = tmp_path / "songs.csv"
    path.write_bytes("title;artist\nŁ;ą\n".encode("cp1250"))
    with pytest.raises(SongListError, match="UTF-8"):
        read_songs(path)
