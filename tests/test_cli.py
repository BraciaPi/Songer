from pathlib import Path

import pytest
from PIL import Image

from songer import cli
from songer.models import Song, YearCheck
from songer.songlist import SongListError, write_songs
from songer.spotify_auth import SpotifyLoginError


def test_build_turns_csv_into_pdf(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    write_songs(cli.SONGS_FILE, [Song("Title", "Artist", 2000, 2000, YearCheck.OK, "https://example.com")])
    Image.new("RGB", (64, 64), "#051f20").save(cli.LOGO_FILE)
    cli.build()
    assert cli.CARDS_FILE.read_bytes().startswith(b"%PDF")


def test_fetch_stops_before_login_when_csv_exists(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    cli.SONGS_FILE.write_text("edits", encoding="utf-8")
    with pytest.raises(SongListError):
        cli.fetch("37i9dQZF1DXcBWIGoYBM5M")


def test_missing_client_id_is_explained(tmp_path: Path) -> None:
    with pytest.raises(SpotifyLoginError, match="Client ID"):
        cli.read_client_id(tmp_path / "client_id.txt")


def test_build_deck_writes_the_chosen_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    write_songs(Path("mix.csv"), [Song("Title", "Artist", 2000, 2000, YearCheck.OK, "https://example.com")])
    Image.new("RGB", (64, 64), "#051f20").save(cli.LOGO_FILE)
    cli.build_deck(Path("mix.csv"), Path("mix.pdf"))
    assert Path("mix.pdf").read_bytes().startswith(b"%PDF")
    assert not cli.CARDS_FILE.exists()


def test_find_stops_before_login_when_output_exists(tmp_path: Path) -> None:
    output: Path = tmp_path / "mix.csv"
    output.write_text("edits", encoding="utf-8")
    with pytest.raises(SongListError):
        cli.find(tmp_path / "wanted.csv", output)


def test_playlist_needs_songs(tmp_path: Path) -> None:
    write_songs(tmp_path / "mix.csv", [])
    with pytest.raises(SongListError, match="no songs"):
        cli.make_playlist(tmp_path / "mix.csv", "Mix")


def test_parse_arguments_reads_find() -> None:
    options = cli.parse_arguments(["find", "wanted.csv", "mix.csv"])
    assert (options.command, options.wanted, options.songs) == ("find", Path("wanted.csv"), Path("mix.csv"))
