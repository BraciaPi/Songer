import { readFileSync } from "node:fs";
import { JSDOM } from "jsdom";
import { describe, expect, it } from "vitest";
import { type Environment, startApp } from "../src/app";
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
  readonly read: (uri: string | null) => void;
}

function harness(search: string): Harness {
  const document: Document = new JSDOM(html).window.document;
  const calls: string[] = [];
  const listeners: Map<string, (event: SdkEvent | null) => void> = new Map();
  let received: SdkPlayerOptions | null = null;
  let resolveScan: (uri: string | null) => void = () => undefined;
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
    pause: async () => {
      calls.push("pause");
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
    scan: (_video, signal) =>
      new Promise((resolve) => {
        calls.push("scan");
        resolveScan = resolve;
        signal.addEventListener("abort", () => resolve(null));
      }),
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
    read: (uri) => resolveScan(uri),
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

const FIRST: string = "spotify:track:first";
const SECOND: string = "spotify:track:second";

const played = (calls: string[]): string[] =>
  calls.filter((call) => call.startsWith("PUT")).map((call) => /"uris":\["([^"]+)"\]/.exec(call)?.[1] ?? "");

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

  it("plays a scanned card, then pauses it, without enabling media details", async () => {
    const { env, document, calls, emit, options, read } = loggedIn();
    await startApp(env);
    const scan = byId(document, "scan") as HTMLButtonElement;
    const toggle = byId(document, "toggle");
    expect(options()?.enableMediaSession).toBe(false);
    expect(scan.disabled).toBe(true);
    emit("ready", { device_id: "device" });
    expect(toggle.hidden).toBe(true);
    scan.click();
    await settle();
    expect(byId(document, "camera").hidden).toBe(false);
    read(FIRST);
    await settle();
    expect(byId(document, "camera").hidden).toBe(true);
    emit("player_state_changed", { paused: false });
    expect(byId(document, "record").classList.contains("playing")).toBe(true);
    expect(toggle.textContent).toBe("Pause");
    expect(byId(document, "status").textContent).toBe("");
    toggle.click();
    await settle();
    emit("player_state_changed", { paused: true });
    expect(byId(document, "status").textContent).toBe("");
    expect(byId(document, "record").classList.contains("playing")).toBe(false);
    expect(calls).toContain("toggle");
    expect(played(calls)).toEqual([FIRST]);
    expect(document.body.textContent).not.toContain(FIRST);
  });

  it("stops the current card before scanning the next one", async () => {
    const { env, document, calls, emit, read } = loggedIn();
    await startApp(env);
    emit("ready", { device_id: "device" });
    byId(document, "scan").click();
    await settle();
    read(FIRST);
    await settle();
    byId(document, "scan").click();
    await settle();
    expect(calls.indexOf("pause")).toBeLessThan(calls.lastIndexOf("scan"));
    emit("player_state_changed", { paused: false });
    expect(byId(document, "record").classList.contains("playing")).toBe(false);
    read(SECOND);
    await settle();
    expect(played(calls)).toEqual([FIRST, SECOND]);
  });

  it("returns to the record when scanning is cancelled", async () => {
    const { env, document, calls, emit } = loggedIn();
    await startApp(env);
    emit("ready", { device_id: "device" });
    byId(document, "scan").click();
    await settle();
    byId(document, "cancel").click();
    await settle();
    expect(byId(document, "camera").hidden).toBe(true);
    expect(byId(document, "record").hidden).toBe(false);
    expect(byId(document, "toggle").hidden).toBe(true);
    expect(played(calls)).toEqual([]);
  });

  it("shows no progress messages", async () => {
    const { env, document, emit, read } = loggedIn();
    const status = byId(document, "status");
    await startApp(env);
    expect(status.textContent).toBe("");
    emit("ready", { device_id: "device" });
    expect(status.textContent).toBe("");
    byId(document, "scan").click();
    await settle();
    expect(status.textContent).toBe("");
    read(FIRST);
    await settle();
    expect(status.textContent).toBe("");
  });

  it("shows a lost connection until the player is ready again", async () => {
    const { env, document, emit } = loggedIn();
    await startApp(env);
    emit("not_ready", null);
    expect(byId(document, "status").textContent).toContain("Connection lost");
    emit("ready", { device_id: "device" });
    expect(byId(document, "status").textContent).toBe("");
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
