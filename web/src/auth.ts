export const SCOPES: string = "streaming user-read-email user-read-private user-modify-playback-state";
const AUTHORIZE_URL: string = "https://accounts.spotify.com/authorize";
const TOKEN_URL: string = "https://accounts.spotify.com/api/token";

export type Fetcher = (url: string, init: RequestInit) => Promise<Response>;

export interface Tokens {
  readonly accessToken: string;
  readonly refreshToken: string;
  readonly expiresAt: number;
}

export class LoginExpiredError extends Error {}

function base64Url(bytes: Uint8Array): string {
  return btoa(String.fromCharCode(...bytes)).replaceAll("+", "-").replaceAll("/", "_").replaceAll("=", "");
}

export function randomText(byteCount: number): string {
  return base64Url(crypto.getRandomValues(new Uint8Array(byteCount)));
}

export async function codeChallenge(verifier: string): Promise<string> {
  const digest: ArrayBuffer = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(verifier));
  return base64Url(new Uint8Array(digest));
}

export function authorizationUrl(clientId: string, redirectUri: string, challenge: string, state: string): string {
  const query: URLSearchParams = new URLSearchParams({
    client_id: clientId,
    response_type: "code",
    redirect_uri: redirectUri,
    scope: SCOPES,
    state,
    code_challenge_method: "S256",
    code_challenge: challenge,
  });
  return `${AUTHORIZE_URL}?${query.toString()}`;
}

export function codeFromCallback(search: string, expectedState: string): string {
  const query: URLSearchParams = new URLSearchParams(search);
  if (query.get("state") !== expectedState) {
    throw new Error("Spotify login failed: the state value does not match.");
  }
  const code: string | null = query.get("code");
  if (code === null) {
    throw new Error(`Spotify login failed: ${query.get("error") ?? "no code returned"}`);
  }
  return code;
}

async function requestTokens(
  fetcher: Fetcher,
  form: Record<string, string>,
  previousRefreshToken: string,
  now: number,
): Promise<Tokens> {
  const response: Response = await fetcher(TOKEN_URL, { method: "POST", body: new URLSearchParams(form) });
  const body: { access_token?: string; refresh_token?: string; expires_in?: number; error?: string } =
    await response.json();
  if (body.error === "invalid_grant") {
    throw new LoginExpiredError("The Spotify login has expired. Log in again.");
  }
  if (!response.ok || body.access_token === undefined || body.expires_in === undefined) {
    throw new Error(`Spotify refused the login (${response.status}).`);
  }
  return {
    accessToken: body.access_token,
    refreshToken: body.refresh_token ?? previousRefreshToken,
    expiresAt: now + body.expires_in * 1000,
  };
}

export function exchangeCode(
  fetcher: Fetcher,
  clientId: string,
  redirectUri: string,
  code: string,
  verifier: string,
  now: number,
): Promise<Tokens> {
  const form: Record<string, string> = {
    client_id: clientId,
    grant_type: "authorization_code",
    code,
    redirect_uri: redirectUri,
    code_verifier: verifier,
  };
  return requestTokens(fetcher, form, "", now);
}

export function refreshTokens(fetcher: Fetcher, clientId: string, refreshToken: string, now: number): Promise<Tokens> {
  const form: Record<string, string> = {
    client_id: clientId,
    grant_type: "refresh_token",
    refresh_token: refreshToken,
  };
  return requestTokens(fetcher, form, refreshToken, now);
}
