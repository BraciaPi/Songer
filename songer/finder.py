import csv
import re
import unicodedata
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from pathlib import Path

from songer.models import Track
from songer.songlist import DELIMITER, ENCODING, SongListError

WANTED_COLUMNS: tuple[str, ...] = ("title", "artist", "year", "group")
GROUPS: tuple[str, ...] = ("pl", "int")
FIRST_MODERN_YEAR: int = 1980
QUOTAS: dict[tuple[str, bool], int] = {
    ("pl", False): 19,
    ("pl", True): 77,
    ("int", False): 29,
    ("int", True): 115,
}
_UNWANTED_VERSIONS: re.Pattern[str] = re.compile(
    r"\b(?:live|karaoke|remix|instrumental|cover|acoustic|sped up|slowed|na zywo)\b"
)
_SUFFIXES: re.Pattern[str] = re.compile(r"\s*[\(\[][^\)\]]*[\)\]]|\s+-\s+.*$")
_FOLDED_LETTERS: dict[int, str] = str.maketrans({"ł": "l", "ø": "o", "&": "and"})


@dataclass(frozen=True)
class Wanted:
    title: str
    artist: str
    year: int
    group: str


def _plain(text: str) -> str:
    decomposed: str = unicodedata.normalize("NFKD", text.casefold().translate(_FOLDED_LETTERS))
    return "".join(character for character in decomposed if not unicodedata.combining(character))


def _key(text: str) -> str:
    return "".join(character for character in _plain(text) if character.isalnum())


def title_key(title: str) -> str:
    return _key(_SUFFIXES.sub("", title)) or _key(title)


def is_match(wanted: Wanted, track: Track) -> bool:
    unwanted: set[str] = set(_UNWANTED_VERSIONS.findall(_plain(track.title)))
    return (
        title_key(track.title) == title_key(wanted.title)
        and _key(wanted.artist) in {_key(artist) for artist in track.artists}
        and unwanted <= set(_UNWANTED_VERSIONS.findall(_plain(wanted.title)))
    )


def matched_track(wanted: Wanted, candidates: Sequence[Track]) -> Track | None:
    for track in candidates:
        if is_match(wanted, track):
            return replace(track, title=wanted.title, artists=(wanted.artist,), year=wanted.year)
    return None


def find_tracks(
    wanted: Sequence[Wanted],
    quotas: dict[tuple[str, bool], int],
    search: Callable[[Wanted], Sequence[Track]],
) -> tuple[list[Track], list[Wanted], dict[tuple[str, bool], int]]:
    remaining: dict[tuple[str, bool], int] = dict(quotas)
    found: list[Track] = []
    missing: list[Wanted] = []
    urls: set[str] = set()
    for song in wanted:
        bucket: tuple[str, bool] = (song.group, song.year >= FIRST_MODERN_YEAR)
        if remaining.get(bucket, 0) == 0:
            continue
        track: Track | None = matched_track(song, search(song))
        if track is None or track.url in urls:
            missing.append(song)
            continue
        found.append(track)
        urls.add(track.url)
        remaining[bucket] -= 1
    return found, missing, {bucket: count for bucket, count in remaining.items() if count}


def read_wanted(path: Path) -> list[Wanted]:
    try:
        with path.open("r", encoding=ENCODING, newline="") as file:
            reader: csv.DictReader[str] = csv.DictReader(file, delimiter=DELIMITER)
            absent: set[str] = set(WANTED_COLUMNS) - set(reader.fieldnames or ())
            if absent:
                raise SongListError(f"{path} lacks columns: {', '.join(sorted(absent))}")
            songs: list[Wanted] = []
            for row in reader:
                if not row["title"] or not row["artist"] or not row["year"].isdigit() or row["group"] not in GROUPS:
                    raise SongListError(f"{path} line {reader.line_num} is incomplete or invalid.")
                songs.append(Wanted(row["title"], row["artist"], int(row["year"]), row["group"]))
            return songs
    except FileNotFoundError as error:
        raise SongListError(f"{path} not found.") from error
