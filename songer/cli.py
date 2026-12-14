import argparse
import sys
import time
from pathlib import Path

import httpx

from songer.models import Song, Track, YearCheck
from songer.musicbrainz import checked_song
from songer.pdf import write_cards
from songer.songlist import SongListError, read_songs, write_songs
from songer.spotify import SpotifyError, fetch_tracks, playlist_id
from songer.spotify_auth import SpotifyLoginError, log_in

CLIENT_ID_FILE: Path = Path("client_id.txt")
SONGS_FILE: Path = Path("songs.csv")
CARDS_FILE: Path = Path("cards.pdf")
LOGO_FILE: Path = Path("logo.webp")
REQUEST_TIMEOUT_SECONDS: float = 30.0


def read_client_id(path: Path) -> str:
    client_id: str = path.read_text(encoding="utf-8-sig").strip() if path.exists() else ""
    if not client_id:
        raise SpotifyLoginError(f"Put your Spotify Client ID in {path} (see README.md).")
    return client_id


def fetch(playlist: str) -> None:
    if SONGS_FILE.exists():
        raise SongListError(f"{SONGS_FILE} already exists. Rename or delete it first.")
    identifier: str = playlist_id(playlist)
    client_id: str = read_client_id(CLIENT_ID_FILE)
    with httpx.Client(timeout=REQUEST_TIMEOUT_SECONDS) as client:
        token: str = log_in(client, client_id)
        tracks: list[Track]
        skipped: int
        tracks, skipped = fetch_tracks(client, token, identifier)
        songs: list[Song] = []
        for number, track in enumerate(tracks, start=1):
            print(f"Checking year {number}/{len(tracks)}")
            songs.append(checked_song(client, track, time.sleep))
    write_songs(SONGS_FILE, songs)
    flagged: int = sum(song.check is not YearCheck.OK for song in songs)
    print(f"Wrote {len(songs)} songs to {SONGS_FILE}. Flagged for review: {flagged}. Skipped: {skipped}.")


def build() -> None:
    songs: list[Song] = read_songs(SONGS_FILE)
    if not songs:
        raise SongListError(f"{SONGS_FILE} has no songs.")
    write_cards(CARDS_FILE, songs, LOGO_FILE)
    print(f"Wrote {len(songs)} cards to {CARDS_FILE}. Print double-sided, flip on the long edge.")


def parse_arguments(arguments: list[str]) -> argparse.Namespace:
    parser: argparse.ArgumentParser = argparse.ArgumentParser(prog="songer")
    commands = parser.add_subparsers(dest="command", required=True)
    fetch_parser: argparse.ArgumentParser = commands.add_parser("fetch", help="import a Spotify playlist")
    fetch_parser.add_argument("playlist", help="playlist link")
    commands.add_parser("build", help="make cards.pdf from songs.csv")
    return parser.parse_args(arguments)


def main() -> None:
    options: argparse.Namespace = parse_arguments(sys.argv[1:])
    try:
        if options.command == "fetch":
            fetch(options.playlist)
        else:
            build()
    except (SongListError, SpotifyError, SpotifyLoginError, httpx.HTTPError, OSError) as error:
        sys.exit(f"Error: {error}")


if __name__ == "__main__":
    main()
