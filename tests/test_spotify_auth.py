from urllib.parse import parse_qs, urlsplit

import httpx
import pytest

from songer.spotify_auth import (
    REDIRECT_URI,
    SpotifyLoginError,
    authorization_url,
    code_challenge,
    code_from_callback,
    exchange_code,
)


def test_code_challenge_matches_rfc_7636_example() -> None:
    assert code_challenge("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk") == "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM"


def test_authorization_url_uses_pkce() -> None:
    query: dict[str, list[str]] = parse_qs(urlsplit(authorization_url("client", "challenge", "state")).query)
    assert query["client_id"] == ["client"]
    assert query["redirect_uri"] == [REDIRECT_URI]
    assert query["code_challenge_method"] == ["S256"]


def test_code_from_callback_returns_code() -> None:
    assert code_from_callback("/callback?code=abc&state=s", "s") == "abc"


@pytest.mark.parametrize("path", ["/callback?code=abc&state=other", "/callback?error=access_denied&state=s"])
def test_code_from_callback_rejects_bad_responses(path: str) -> None:
    with pytest.raises(SpotifyLoginError):
        code_from_callback(path, "s")


def test_exchange_code_returns_access_token() -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        form: dict[str, list[str]] = parse_qs(request.content.decode())
        assert form["code_verifier"] == ["verifier"]
        assert "client_secret" not in form
        return httpx.Response(200, json={"access_token": "token"})

    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        assert exchange_code(client, "client", "code", "verifier") == "token"


def test_exchange_code_reports_refusal() -> None:
    with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(400))) as client:
        with pytest.raises(SpotifyLoginError):
            exchange_code(client, "client", "code", "verifier")
