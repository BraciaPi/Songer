import { describe, expect, it } from "vitest";
import {
  authorizationUrl,
  codeChallenge,
  codeFromCallback,
  exchangeCode,
  LoginExpiredError,
  randomText,
  refreshTokens,
  type Tokens,
} from "../src/auth";
import { json } from "./fakes";

describe("login helpers", () => {
  it("matches the RFC 7636 challenge example", async () => {
    expect(await codeChallenge("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk")).toBe(
      "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM",
    );
  });

  it("creates URL-safe random text", () => {
    expect(randomText(64)).toMatch(/^[A-Za-z0-9_-]{86}$/);
    expect(randomText(16)).not.toBe(randomText(16));
  });

  it("builds a PKCE authorization URL", () => {
    const url: URL = new URL(authorizationUrl("client", "https://x.test/app/", "challenge", "state"));
    expect(url.searchParams.get("redirect_uri")).toBe("https://x.test/app/");
    expect(url.searchParams.get("code_challenge_method")).toBe("S256");
    expect(url.searchParams.get("scope")).toContain("streaming");
  });

  it("reads the code only when the state matches", () => {
    expect(codeFromCallback("?code=abc&state=s", "s")).toBe("abc");
    expect(() => codeFromCallback("?code=abc&state=other", "s")).toThrow("state");
    expect(() => codeFromCallback("?error=access_denied&state=s", "s")).toThrow("access_denied");
  });
});

describe("tokens", () => {
  it("exchanges a code without a client secret", async () => {
    let sent: URLSearchParams = new URLSearchParams();
    const tokens: Tokens = await exchangeCode(
      async (_url: string, init: RequestInit): Promise<Response> => {
        sent = init.body as URLSearchParams;
        return json(200, { access_token: "a", refresh_token: "r", expires_in: 3600 });
      },
      "client",
      "https://x.test/",
      "code",
      "verifier",
      1000,
    );
    expect(tokens).toEqual({ accessToken: "a", refreshToken: "r", expiresAt: 3_601_000 });
    expect(sent.has("client_secret")).toBe(false);
  });

  it("keeps the old refresh token when none is returned", async () => {
    const tokens: Tokens = await refreshTokens(
      async () => json(200, { access_token: "a", expires_in: 1 }),
      "client",
      "old",
      0,
    );
    expect(tokens.refreshToken).toBe("old");
  });

  it("separates an expired login from other failures", async () => {
    await expect(refreshTokens(async () => json(400, { error: "invalid_grant" }), "c", "r", 0)).rejects.toThrow(
      LoginExpiredError,
    );
    await expect(refreshTokens(async () => json(503, {}), "c", "r", 0)).rejects.toThrow("503");
  });
});
