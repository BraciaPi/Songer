import base64
import hashlib
import secrets
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlencode, urlsplit

import httpx

REDIRECT_HOST: str = "127.0.0.1"
REDIRECT_PORT: int = 8888
REDIRECT_PATH: str = "/callback"
REDIRECT_URI: str = f"http://{REDIRECT_HOST}:{REDIRECT_PORT}{REDIRECT_PATH}"
SCOPES: str = "playlist-read-private playlist-read-collaborative playlist-modify-private"
AUTHORIZE_URL: str = "https://accounts.spotify.com/authorize"
TOKEN_URL: str = "https://accounts.spotify.com/api/token"
LOGIN_TIMEOUT_SECONDS: float = 300.0


class SpotifyLoginError(Exception):
    pass


def code_challenge(verifier: str) -> str:
    digest: bytes = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")


def authorization_url(client_id: str, challenge: str, state: str) -> str:
    query: str = urlencode(
        {
            "client_id": client_id,
            "response_type": "code",
            "redirect_uri": REDIRECT_URI,
            "scope": SCOPES,
            "state": state,
            "code_challenge_method": "S256",
            "code_challenge": challenge,
        }
    )
    return f"{AUTHORIZE_URL}?{query}"


def code_from_callback(request_path: str, expected_state: str) -> str:
    query: dict[str, list[str]] = parse_qs(urlsplit(request_path).query)
    if query.get("state") != [expected_state]:
        raise SpotifyLoginError("Spotify login failed: the state value does not match.")
    if "code" not in query:
        reason: str = query.get("error", ["no code returned"])[0]
        raise SpotifyLoginError(f"Spotify login failed: {reason}")
    return query["code"][0]


def _wait_for_callback(login_url: str) -> str:
    received_paths: list[str] = []

    class CallbackHandler(BaseHTTPRequestHandler):
        timeout = 10

        def do_GET(self) -> None:
            if urlsplit(self.path).path != REDIRECT_PATH:
                self.send_error(404)
                return
            received_paths.append(self.path)
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"Login received. You can close this tab.")

        def log_message(self, format: str, *args: object) -> None:
            return

    with HTTPServer((REDIRECT_HOST, REDIRECT_PORT), CallbackHandler) as server:
        server.timeout = 1.0
        print(f"Opening the browser for Spotify login. If nothing opens, visit:\n{login_url}")
        webbrowser.open(login_url)
        deadline: float = time.monotonic() + LOGIN_TIMEOUT_SECONDS
        while not received_paths:
            if time.monotonic() > deadline:
                raise SpotifyLoginError("Spotify login timed out.")
            server.handle_request()
    return received_paths[0]


def exchange_code(client: httpx.Client, client_id: str, code: str, verifier: str) -> str:
    response: httpx.Response = client.post(
        TOKEN_URL,
        data={
            "client_id": client_id,
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": REDIRECT_URI,
            "code_verifier": verifier,
        },
    )
    if response.status_code != 200:
        raise SpotifyLoginError(f"Spotify refused the login: {response.status_code} {response.text}")
    token: str = response.json()["access_token"]
    return token


def log_in(client: httpx.Client, client_id: str) -> str:
    verifier: str = secrets.token_urlsafe(64)
    state: str = secrets.token_urlsafe(16)
    login_url: str = authorization_url(client_id, code_challenge(verifier), state)
    request_path: str = _wait_for_callback(login_url)
    return exchange_code(client, client_id, code_from_callback(request_path, state), verifier)
