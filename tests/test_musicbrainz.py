from typing import Any

import httpx
import pytest

from songer.models import Song, Track, YearCheck
from songer.musicbrainz import checked_song, earliest_year, lookup_year, search_query


def no_sleep(seconds: float) -> None:
    return None


def recording(score: int, date: str) -> dict[str, Any]:
    return {"score": score, "first-release-date": date}


def check(response: httpx.Response, year: int) -> Song:
    track: Track = Track("Song - Remastered 2011", ("Artist", "Guest"), year, "url")
    with httpx.Client(transport=httpx.MockTransport(lambda request: response)) as client:
        return checked_song(client, track, no_sleep)


def test_earliest_year_ignores_weak_matches_and_missing_dates() -> None:
    payload: dict[str, Any] = {
        "recordings": [recording(100, "1985-01-01"), recording(95, "1975"), recording(50, "1960"), recording(100, "")]
    }
    assert earliest_year(payload) == 1975


def test_search_query_escapes_quotes() -> None:
    assert search_query('The "Best"', "A") == 'recording:"The \\"Best\\"" AND artist:"A"'


@pytest.mark.parametrize(
    ("dates", "expected_check", "expected_year"),
    [
        (["1975"], YearCheck.OK, 1975),
        (["1970"], YearCheck.DIFFERS, 1970),
        ([], YearCheck.NOT_FOUND, None),
    ],
)
def test_checked_song_flags_years(dates: list[str], expected_check: YearCheck, expected_year: int | None) -> None:
    payload: dict[str, Any] = {"recordings": [recording(100, date) for date in dates]}
    song: Song = check(httpx.Response(200, json=payload), 1975)
    assert (song.check, song.musicbrainz_year, song.year) == (expected_check, expected_year, 1975)
    assert (song.title, song.artist) == ("Song", "Artist, Guest")


def test_checked_song_survives_service_failure() -> None:
    assert check(httpx.Response(503), 1975).check is YearCheck.LOOKUP_FAILED


def test_lookup_year_retries_with_growing_pauses() -> None:
    responses: list[httpx.Response] = [
        httpx.Response(503),
        httpx.Response(503),
        httpx.Response(200, json={"recordings": [recording(100, "1975")]}),
    ]
    pauses: list[float] = []
    with httpx.Client(transport=httpx.MockTransport(lambda request: responses.pop(0))) as client:
        assert lookup_year(client, "Song", "Artist", pauses.append) == 1975
    assert pauses == sorted(set(pauses))
    assert len(pauses) == 3
