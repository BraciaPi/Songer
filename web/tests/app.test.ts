import { readFileSync } from "node:fs";
import { JSDOM } from "jsdom";
import { describe, expect, it } from "vitest";
import { type Environment, startApp, TEST_TRACK_URI } from "../src/app";
import type { SdkEvent, SdkPlayer, SdkPlayerOptions } from "../src/sdk";
import { loadTokens, saveClientId, savePendingLogin, saveTokens } from "../src/storage";
import { json, memoryStorage } from "./fakes";

const html: string = readFileSync("index.html", "utf-8");

interface Harness {
  readonly env: Environment;
  readonly document: Document;
  readonly calls: string[];
  readonly emit: (name: string, event: SdkEvent | null) => void;
  readonly options: () => SdkPlayerOptions | null;
}

function harness(search: string): Harness {
  const document: Document = new JSDOM(html).window.document;
  const calls: string[] = [];
  const listeners: Map<string, (event: SdkEvent | null) => void> = new Map();
  let received: SdkPlayerOptions | null = null;
  const player: SdkPlayer = {
    addListener: (name, listener) => {
      listeners.set(name, listener);
      return true;
    },
    connect: async () => true,
    activateElement: async () => {
      calls.push("activate");
    },
    togglePlay: async () => {
      calls.push("toggle");
    },
    disconnect: () => {
      calls.push("disconnect");
    },
  };
  const env: Environment = {
    document,
    storage: memoryStorage(),
    fetcher: async (url, init) => {
      calls.push(`${init.method} ${url} ${String(init.body)}`);
      return url.includes("/api/token")
        ? json(200, { access_token: "a", refresh_token: "r", expires_in: 3600 })
        : new Response(null, { status: 204 });
    },
    createPlayer: async (options) => {
      received = options;
      return player;
    },
    now: () => 0,
    redirectUri: "https://x.test/songer/",
    search,
    navigate: (url) => calls.push(`navigate ${url}`),
    clearSearch: () => calls.push("clearSearch"),
  };
  return {
    env,
    document,
    calls,
    emit: (name, event) => listeners.get(name)?.(event),
    options: () => received,
  };
}

function loggedIn(): Harness {
  const built: Harness = harness("");
  saveClientId(built.env.storage, "client");
  saveTokens(built.env.storage, { accessToken: "a", refreshToken: "r", expiresAt: 1_000_000 });
  return built;
}

const byId = (document: Document, id: string): HTMLElement => document.getElementById(id) as HTMLElement;

const settle = (): Promise<void> => new Promise((resolve) => setTimeout(resolve, 20));

describe("startApp", () => {
  it("asks for a client ID and sends the user to Spotify", async () => {
    const { env, document, calls } = harness("");
    await startApp(env);
    expect(byId(document, "setup").hidden).toBe(false);
    expect(byId(document, "redirect-uri").textContent).toBe("https://x.test/songer/");
    (byId(document, "client-id") as HTMLInputElement).value = " client ";
    byId(document, "setup").dispatchEvent(new document.defaultView!.Event("submit", { cancelable: true }));
    await settle();
    expect(calls[0]).toContain("navigate https://accounts.spotify.com/authorize?client_id=client&");
  });

  it("completes a login and shows the player", async () => {
    const { env, document, calls } = harness("?code=abc&state=s");
    saveClientId(env.storage, "client");
    savePendingLogin(env.storage, { verifier: "v", state: "s" });
    await startApp(env);
    expect(loadTokens(env.storage)?.accessToken).toBe("a");
    expect(byId(document, "player").hidden).toBe(false);
    expect(calls).toContain("clearSearch");
  });

  it("shows login errors", async () => {
    const { env, document } = harness("?error=access_denied&state=s");
    saveClientId(env.storage, "client");
    savePendingLogin(env.storage, { verifier: "v", state: "s" });
    await startApp(env);
    expect(byId(document, "status").textContent).toContain("access_denied");
    expect(byId(document, "setup").hidden).toBe(false);
  });

  it("starts the song once, then toggles it, without enabling media details", async () => {
    const { env, document, calls, emit, options } = loggedIn();
    await startApp(env);
    const toggle = byId(document, "toggle") as HTMLButtonElement;
    expect(options()?.enableMediaSession).toBe(false);
    expect(toggle.disabled).toBe(true);
    emit("ready", { device_id: "device" });
    toggle.click();
    await settle();
    emit("player_state_changed", { paused: false });
    expect(toggle.textContent).toBe("Pause");
    toggle.click();
    await settle();
    expect(calls.filter((call) => call.startsWith("PUT"))).toEqual([
      `PUT https://api.spotify.com/v1/me/player/play?device_id=device {"uris":["${TEST_TRACK_URI}"]}`,
    ]);
    expect(calls).toContain("toggle");
  });

  it("logs out", async () => {
    const { env, document, calls } = loggedIn();
    await startApp(env);
    byId(document, "forget").click();
    expect(loadTokens(env.storage)).toBeNull();
    expect(calls).toContain("disconnect");
    expect(byId(document, "setup").hidden).toBe(false);
  });
});
