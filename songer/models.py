from dataclasses import dataclass
from enum import StrEnum


class YearCheck(StrEnum):
    OK = ""
    DIFFERS = "differs"
    NOT_FOUND = "not found"
    LOOKUP_FAILED = "lookup failed"


@dataclass(frozen=True)
class Track:
    title: str
    artists: tuple[str, ...]
    year: int
    url: str


@dataclass(frozen=True)
class Song:
    title: str
    artist: str
    year: int
    musicbrainz_year: int | None
    check: YearCheck
    url: str
