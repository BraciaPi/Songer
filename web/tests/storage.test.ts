import { describe, expect, it } from "vitest";
import {
  clearTokens,
  loadClientId,
  loadTokens,
  saveClientId,
  savePendingLogin,
  saveTokens,
  takePendingLogin,
} from "../src/storage";
import { memoryStorage } from "./fakes";

describe("storage", () => {
  it("keeps the client ID and tokens until tokens are cleared", () => {
    const storage: Storage = memoryStorage();
    saveClientId(storage, "client");
    saveTokens(storage, { accessToken: "a", refreshToken: "r", expiresAt: 1 });
    expect(loadTokens(storage)?.refreshToken).toBe("r");
    clearTokens(storage);
    expect(loadTokens(storage)).toBeNull();
    expect(loadClientId(storage)).toBe("client");
  });

  it("hands out a pending login only once", () => {
    const storage: Storage = memoryStorage();
    savePendingLogin(storage, { verifier: "v", state: "s" });
    expect(takePendingLogin(storage)).toEqual({ verifier: "v", state: "s" });
    expect(takePendingLogin(storage)).toBeNull();
  });
});
