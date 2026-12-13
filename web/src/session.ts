import { type Fetcher, LoginExpiredError, refreshTokens, type Tokens } from "./auth";
import { loadClientId, loadTokens, saveTokens } from "./storage";

const EXPIRY_MARGIN_MS: number = 60_000;

export async function accessToken(storage: Storage, fetcher: Fetcher, now: number): Promise<string> {
  const tokens: Tokens | null = loadTokens(storage);
  const clientId: string | null = loadClientId(storage);
  if (tokens === null || clientId === null) {
    throw new LoginExpiredError("Log in to Spotify first.");
  }
  if (tokens.expiresAt - EXPIRY_MARGIN_MS > now) {
    return tokens.accessToken;
  }
  const fresh: Tokens = await refreshTokens(fetcher, clientId, tokens.refreshToken, now);
  saveTokens(storage, fresh);
  return fresh.accessToken;
}
