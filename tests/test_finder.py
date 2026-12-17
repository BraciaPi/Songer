from pathlib import Path

import pytest

from songer.finder import Wanted, find_tracks, is_match, matched_track, read_wanted
from songer.models import Track
from songer.songlist import SongListError


def track(title: str, artist: str, url: str) -> Track:
    return Track(title, (artist,), 2011, url)


@pytest.mark.parametrize(
    "title, artist",
    [
        ("Malgoska - Remastered 2011", "Maryla Rodowicz"),
        ("Małgośka (Radio Edit)", "MARYLA RODOWICZ"),
    ],
)
def test_match_ignores_accents_case_and_editions(title: str, artist: str) -> None:
    assert is_match(Wanted("Małgośka", "Maryla Rodowicz", 1974, "pl"), track(title, artist, "u"))


@pytest.mark.parametrize(
    "title, artist",
    [("Małgośka", "Someone Else"), ("Małgośka - Live", "Maryla Rodowicz"), ("Inna", "Maryla Rodowicz")],
)
def test_match_rejects_covers_live_versions_and_other_songs(title: str, artist: str) -> None:
    assert not is_match(Wanted("Małgośka", "Maryla Rodowicz", 1974, "pl"), track(title, artist, "u"))


def test_matched_track_keeps_wanted_text_and_year() -> None:
    wanted: Wanted = Wanted("ABC", "The Jackson 5", 1970, "int")
    found = matched_track(wanted, [track("ABC - Remastered", "The Jackson 5", "u")])
    assert found == Track("ABC", ("The Jackson 5",), 1970, "u")


def test_find_tracks_fills_quotas_and_uses_reserves() -> None:
    wanted: list[Wanted] = [
        Wanted("Missing", "A", 1990, "pl"),
        Wanted("First", "A", 1990, "pl"),
        Wanted("Extra", "A", 1991, "pl"),
        Wanted("Old", "B", 1960, "int"),
    ]
    searched: list[str] = []

    def search(song: Wanted) -> list[Track]:
        searched.append(song.title)
        return [] if song.title == "Missing" else [track(song.title, song.artist, song.title)]

    found, missing, unfilled = find_tracks(wanted, {("pl", True): 1, ("int", False): 2}, search)

    assert [item.title for item in found] == ["First", "Old"]
    assert [item.title for item in missing] == ["Missing"]
    assert unfilled == {("int", False): 1}
    assert "Extra" not in searched


def test_read_wanted_reads_rows(tmp_path: Path) -> None:
    path: Path = tmp_path / "wanted.csv"
    path.write_text("title;artist;year;group\nABC;The Jackson 5;1970;int\n", encoding="utf-8-sig")
    assert read_wanted(path) == [Wanted("ABC", "The Jackson 5", 1970, "int")]


@pytest.mark.parametrize("row", ["ABC;X;soon;int", "ABC;X;1970;de", ";X;1970;pl"])
def test_read_wanted_rejects_bad_rows(tmp_path: Path, row: str) -> None:
    path: Path = tmp_path / "wanted.csv"
    path.write_text(f"title;artist;year;group\n{row}\n", encoding="utf-8")
    with pytest.raises(SongListError, match="line 2"):
        read_wanted(path)
