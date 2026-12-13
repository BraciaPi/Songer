from collections.abc import Callable
from typing import Any

import httpx

from songer.models import Song, Track, YearCheck
from songer.titles import clean_title

SEARCH_URL: str = "https://musicbrainz.org/ws/2/recording"
USER_AGENT: str = "songer-card-generator/0.1"
MINIMUM_SCORE: int = 90
REQUEST_INTERVAL_SECONDS: float = 1.1
ATTEMPTS: int = 4


class MusicBrainzError(Exception):
    pass


def _quote(value: str) -> str:
    escaped: str = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def search_query(title: str, artist: str) -> str:
    return f"recording:{_quote(title)} AND artist:{_quote(artist)}"


def earliest_year(payload: dict[str, Any]) -> int | None:
    years: list[int] = []
    for recording in payload.get("recordings", []):
        year_text: str = recording.get("first-release-date", "")[:4]
        if recording.get("score", 0) >= MINIMUM_SCORE and year_text.isdigit():
            years.append(int(year_text))
    return min(years, default=None)


def lookup_year(client: httpx.Client, title: str, artist: str, sleep: Callable[[float], None]) -> int | None:
    failure: str = ""
    for attempt in range(1, ATTEMPTS + 1):
        sleep(REQUEST_INTERVAL_SECONDS * attempt)
        try:
            response: httpx.Response = client.get(
                SEARCH_URL,
                params={"query": search_query(title, artist), "fmt": "json", "limit": "100"},
                headers={"User-Agent": USER_AGENT},
            )
        except httpx.HTTPError as error:
            failure = str(error)
            continue
        if response.status_code == 200:
            return earliest_year(response.json())
        failure = f"HTTP {response.status_code}"
    raise MusicBrainzError(failure)


def checked_song(client: httpx.Client, track: Track, sleep: Callable[[float], None]) -> Song:
    title: str = clean_title(track.title)
    found: int | None = None
    check: YearCheck
    try:
        found = lookup_year(client, title, track.artists[0], sleep)
    except MusicBrainzError:
        check = YearCheck.LOOKUP_FAILED
    else:
        if found is None:
            check = YearCheck.NOT_FOUND
        elif found != track.year:
            check = YearCheck.DIFFERS
        else:
            check = YearCheck.OK
    return Song(
        title=title,
        artist=", ".join(track.artists),
        year=track.year,
        musicbrainz_year=found,
        check=check,
        url=track.url,
    )
