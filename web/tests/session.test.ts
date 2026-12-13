import { describe, expect, it } from "vitest";
import { LoginExpiredError } from "../src/auth";
import { accessToken } from "../src/session";
import { loadTokens, saveClientId, saveTokens } from "../src/storage";
import { json, memoryStorage } from "./fakes";

function loggedIn(expiresAt: number): Storage {
  const storage: Storage = memoryStorage();
  saveClientId(storage, "client");
  saveTokens(storage, { accessToken: "old", refreshToken: "r", expiresAt });
  return storage;
}

describe("accessToken", () => {
  it("reuses a valid token", async () => {
    const fail = async (): Promise<Response> => Promise.reject(new Error("no request expected"));
    expect(await accessToken(loggedIn(1_000_000), fail, 0)).toBe("old");
  });

  it("refreshes and saves an expiring token", async () => {
    const storage: Storage = loggedIn(30_000);
    const fetcher = async (): Promise<Response> => json(200, { access_token: "new", expires_in: 3600 });
    expect(await accessToken(storage, fetcher, 0)).toBe("new");
    expect(loadTokens(storage)?.accessToken).toBe("new");
  });

  it("requires a login", async () => {
    await expect(accessToken(memoryStorage(), async () => json(200, {}), 0)).rejects.toThrow(LoginExpiredError);
  });
});
