import argparse
import sys
import time
from pathlib import Path

import httpx

from songer.finder import QUOTAS, Wanted, find_tracks, read_wanted
from songer.models import Song, Track, YearCheck
from songer.musicbrainz import checked_song
from songer.pdf import write_cards
from songer.songlist import SongListError, read_songs, write_songs
from songer.spotify import SpotifyError, create_playlist, fetch_tracks, playlist_id, search_tracks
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


def find(wanted_file: Path, songs_file: Path) -> None:
    if songs_file.exists():
        raise SongListError(f"{songs_file} already exists. Rename or delete it first.")
    wanted: list[Wanted] = read_wanted(wanted_file)
    client_id: str = read_client_id(CLIENT_ID_FILE)
    with httpx.Client(timeout=REQUEST_TIMEOUT_SECONDS) as client:
        token: str = log_in(client, client_id)

        def search(song: Wanted) -> list[Track]:
            print(f"Searching {song.artist} - {song.title}", flush=True)
            return search_tracks(client, token, f"{song.title} {song.artist}", time.sleep)

        tracks, missing, unfilled = find_tracks(wanted, QUOTAS, search)
        songs: list[Song] = []
        for number, track in enumerate(tracks, start=1):
            print(f"Checking year {number}/{len(tracks)}", flush=True)
            songs.append(checked_song(client, track, time.sleep))
    write_songs(songs_file, songs)
    for song in missing:
        print(f"Not on Spotify: {song.artist} - {song.title}")
    for (group, modern), count in unfilled.items():
        print(f"Short by {count}: {group}, {'1980 and later' if modern else 'before 1980'}")
    print(f"Wrote {len(songs)} songs to {songs_file}.")


def make_playlist(songs_file: Path, name: str) -> None:
    songs: list[Song] = read_songs(songs_file)
    if not songs:
        raise SongListError(f"{songs_file} has no songs.")
    client_id: str = read_client_id(CLIENT_ID_FILE)
    with httpx.Client(timeout=REQUEST_TIMEOUT_SECONDS) as client:
        token: str = log_in(client, client_id)
        link: str = create_playlist(client, token, name, [song.url for song in songs])
    print(f"Created a private playlist with {len(songs)} songs: {link}")


def build_deck(songs_file: Path, cards_file: Path) -> None:
    songs: list[Song] = read_songs(songs_file)
    if not songs:
        raise SongListError(f"{songs_file} has no songs.")
    write_cards(cards_file, songs, LOGO_FILE)
    print(f"Wrote {len(songs)} cards to {cards_file}. Print double-sided, flip on the long edge.")


def build() -> None:
    build_deck(SONGS_FILE, CARDS_FILE)


def parse_arguments(arguments: list[str]) -> argparse.Namespace:
    parser: argparse.ArgumentParser = argparse.ArgumentParser(prog="songer")
    commands = parser.add_subparsers(dest="command", required=True)
    fetch_parser: argparse.ArgumentParser = commands.add_parser("fetch", help="import a Spotify playlist")
    fetch_parser.add_argument("playlist", help="playlist link")
    commands.add_parser("build", help="make cards.pdf from songs.csv")
    find_parser: argparse.ArgumentParser = commands.add_parser("find", help="look up a wanted list on Spotify")
    find_parser.add_argument("wanted", type=Path, help="CSV with title;artist;year;group")
    find_parser.add_argument("songs", type=Path, help="song list to write")
    playlist_parser: argparse.ArgumentParser = commands.add_parser("playlist", help="make a private playlist")
    playlist_parser.add_argument("songs", type=Path, help="song list")
    playlist_parser.add_argument("name", help="playlist name")
    deck_parser: argparse.ArgumentParser = commands.add_parser("build-deck", help="make cards from a chosen list")
    deck_parser.add_argument("songs", type=Path, help="song list")
    deck_parser.add_argument("cards", type=Path, help="PDF to write")
    return parser.parse_args(arguments)


def main() -> None:
    options: argparse.Namespace = parse_arguments(sys.argv[1:])
    try:
        if options.command == "fetch":
            fetch(options.playlist)
        elif options.command == "find":
            find(options.wanted, options.songs)
        elif options.command == "playlist":
            make_playlist(options.songs, options.name)
        elif options.command == "build-deck":
            build_deck(options.songs, options.cards)
        else:
            build()
    except (SongListError, SpotifyError, SpotifyLoginError, httpx.HTTPError, OSError) as error:
        sys.exit(f"Error: {error}")


if __name__ == "__main__":
    main()
