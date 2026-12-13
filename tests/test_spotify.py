from typing import Any

import httpx
import pytest

from songer.models import Track
from songer.spotify import SpotifyError, fetch_tracks, parse_track, playlist_id

IDENTIFIER: str = "37i9dQZF1DXcBWIGoYBM5M"


def entry(track_id: str, release_date: str) -> dict[str, Any]:
    return {
        "item": {
            "id": track_id,
            "type": "track",
            "name": "Song",
            "is_local": False,
            "artists": [{"name": "First"}, {"name": "Second"}],
            "album": {"release_date": release_date},
        }
    }


@pytest.mark.parametrize(
    "reference",
    [
        f"https://open.spotify.com/playlist/{IDENTIFIER}?si=abc",
        f"spotify:playlist:{IDENTIFIER}",
        IDENTIFIER,
    ],
)
def test_playlist_id_accepts_common_forms(reference: str) -> None:
    assert playlist_id(reference) == IDENTIFIER


def test_playlist_id_rejects_other_text() -> None:
    with pytest.raises(SpotifyError):
        playlist_id("hello")


def test_parse_track_reads_fields() -> None:
    assert parse_track(entry("abc", "1981-12")) == Track(
        "Song", ("First", "Second"), 1981, "https://open.spotify.com/track/abc"
    )


@pytest.mark.parametrize(
    "unusable",
    [{"item": None}, {"item": {"type": "episode", "id": "x"}}, entry("abc", "0000"), entry("", "1990")],
)
def test_parse_track_skips_unusable_entries(unusable: dict[str, Any]) -> None:
    assert parse_track(unusable) is None


def test_fetch_tracks_follows_pages_and_counts_skipped() -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == "Bearer token"
        if request.url.params.get("offset") == "100":
            return httpx.Response(200, json={"items": [entry("b", "1999")], "next": None})
        next_url: str = f"https://api.spotify.com/v1/playlists/{IDENTIFIER}/items?offset=100"
        return httpx.Response(200, json={"items": [entry("a", "1980"), {"item": None}], "next": next_url})

    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        tracks, skipped = fetch_tracks(client, "token", IDENTIFIER)

    assert [track.year for track in tracks] == [1980, 1999]
    assert skipped == 1


def test_fetch_tracks_explains_forbidden_playlist() -> None:
    with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(403))) as client:
        with pytest.raises(SpotifyError, match="own or collaborate"):
            fetch_tracks(client, "token", IDENTIFIER)
