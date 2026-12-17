import re
from collections.abc import Callable, Sequence
from typing import Any

import httpx

from songer.models import Track

API_URL: str = "https://api.spotify.com/v1"
PAGE_SIZE: int = 100
SEARCH_LIMIT: int = 10
SEARCH_ATTEMPTS: int = 5
LONGEST_WAIT_SECONDS: int = 120
_PLAYLIST_PATTERN: re.Pattern[str] = re.compile(r"(?:playlist[/:])?([A-Za-z0-9]{22})(?:[?#/].*)?$")


class SpotifyError(Exception):
    pass


def playlist_id(reference: str) -> str:
    match: re.Match[str] | None = _PLAYLIST_PATTERN.search(reference.strip())
    if match is None:
        raise SpotifyError(f"Not a Spotify playlist link: {reference}")
    return match.group(1)


def parse_track(entry: dict[str, Any]) -> Track | None:
    item: dict[str, Any] | None = entry.get("item")
    if item is None or item.get("type") != "track" or item.get("is_local") or not item.get("id"):
        return None
    release_date: str = (item.get("album") or {}).get("release_date") or ""
    year_text: str = release_date[:4]
    if not year_text.isdigit() or int(year_text) == 0:
        return None
    return Track(
        title=item["name"],
        artists=tuple(artist["name"] for artist in item["artists"]),
        year=int(year_text),
        url=f"https://open.spotify.com/track/{item['id']}",
    )


def _get_page(client: httpx.Client, url: str, token: str) -> dict[str, Any]:
    response: httpx.Response = client.get(url, headers={"Authorization": f"Bearer {token}"})
    if response.status_code == 403:
        raise SpotifyError(
            "Spotify refused access (403). You must own or collaborate on the playlist, "
            "and the app owner needs Premium."
        )
    if response.status_code != 200:
        raise SpotifyError(f"Spotify request failed: {response.status_code} {response.text}")
    page: dict[str, Any] = response.json()
    return page


def fetch_tracks(client: httpx.Client, token: str, identifier: str) -> tuple[list[Track], int]:
    url: str | None = f"{API_URL}/playlists/{identifier}/items?limit={PAGE_SIZE}"
    tracks: list[Track] = []
    skipped: int = 0
    while url is not None:
        page: dict[str, Any] = _get_page(client, url, token)
        for entry in page["items"]:
            track: Track | None = parse_track(entry)
            if track is None:
                skipped += 1
            else:
                tracks.append(track)
        url = page["next"]
    return tracks, skipped


def search_tracks(
    client: httpx.Client, token: str, query: str, sleep: Callable[[float], None]
) -> list[Track]:
    for _ in range(SEARCH_ATTEMPTS):
        response: httpx.Response = client.get(
            f"{API_URL}/search",
            params={"q": query, "type": "track", "limit": str(SEARCH_LIMIT)},
            headers={"Authorization": f"Bearer {token}"},
        )
        if response.status_code == 200:
            parsed: list[Track | None] = [parse_track({"item": item}) for item in response.json()["tracks"]["items"]]
            return [track for track in parsed if track is not None]
        if response.status_code != 429:
            raise SpotifyError(f"Spotify search failed: {response.status_code} {response.text}")
        wait: int = int(response.headers.get("Retry-After", "1"))
        if wait > LONGEST_WAIT_SECONDS:
            raise SpotifyError(f"Spotify asks to wait {wait} seconds. Try again later.")
        sleep(wait)
    raise SpotifyError("Spotify is still limiting requests. Try again later.")


def _post(client: httpx.Client, url: str, token: str, body: dict[str, Any]) -> dict[str, Any]:
    response: httpx.Response = client.post(url, json=body, headers={"Authorization": f"Bearer {token}"})
    if response.status_code not in (200, 201):
        raise SpotifyError(f"Spotify request failed: {response.status_code} {response.text}")
    result: dict[str, Any] = response.json()
    return result


def create_playlist(client: httpx.Client, token: str, name: str, urls: Sequence[str]) -> str:
    created: dict[str, Any] = _post(client, f"{API_URL}/me/playlists", token, {"name": name, "public": False})
    uris: list[str] = [f"spotify:track:{url.rsplit('/', 1)[-1]}" for url in urls]
    for start in range(0, len(uris), PAGE_SIZE):
        _post(
            client,
            f"{API_URL}/playlists/{created['id']}/items",
            token,
            {"uris": uris[start : start + PAGE_SIZE]},
        )
    return f"https://open.spotify.com/playlist/{created['id']}"
