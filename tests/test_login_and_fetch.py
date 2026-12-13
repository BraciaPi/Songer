import sys
import threading
import urllib.request
import webbrowser
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest

from songer import cli, spotify_auth
from songer.models import Song, Track, YearCheck
from songer.songlist import read_songs


def test_log_in_receives_browser_callback(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_browser(login_url: str) -> bool:
        state: str = parse_qs(urlsplit(login_url).query)["state"][0]
        callback: str = f"{spotify_auth.REDIRECT_URI}?code=abc&state={state}"
        threading.Thread(target=lambda: urllib.request.urlopen(callback, timeout=10).read()).start()
        return True

    monkeypatch.setattr(webbrowser, "open", fake_browser)
    transport: httpx.MockTransport = httpx.MockTransport(
        lambda request: httpx.Response(200, json={"access_token": "token"})
    )
    with httpx.Client(transport=transport) as client:
        assert spotify_auth.log_in(client, "client") == "token"


def test_fetch_writes_checked_songs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    cli.CLIENT_ID_FILE.write_text("client\n", encoding="utf-8")
    song: Song = Song("Title", "Artist", 1990, 1990, YearCheck.OK, "url")
    monkeypatch.setattr(cli, "log_in", lambda client, client_id: "token")
    monkeypatch.setattr(
        cli, "fetch_tracks", lambda client, token, identifier: ([Track("Title", ("Artist",), 1990, "url")], 0)
    )
    monkeypatch.setattr(cli, "checked_song", lambda client, track, sleep: song)
    cli.fetch("37i9dQZF1DXcBWIGoYBM5M")
    assert read_songs(cli.SONGS_FILE) == [song]


def test_main_reports_errors_without_traceback(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["songer", "build"])
    with pytest.raises(SystemExit, match="Error: songs.csv not found"):
        cli.main()
