import { startTrack } from "./api";
import {
  authorizationUrl,
  codeChallenge,
  codeFromCallback,
  exchangeCode,
  type Fetcher,
  LoginExpiredError,
  randomText,
  type Tokens,
} from "./auth";
import type { PlayerFactory, SdkEvent, SdkPlayer } from "./sdk";
import { accessToken } from "./session";
import {
  clearTokens,
  loadClientId,
  loadTokens,
  type PendingLogin,
  saveClientId,
  savePendingLogin,
  saveTokens,
  takePendingLogin,
} from "./storage";

const ERROR_EVENTS: readonly string[] = [
  "initialization_error",
  "authentication_error",
  "account_error",
  "playback_error",
];

export interface Environment {
  readonly document: Document;
  readonly storage: Storage;
  readonly fetcher: Fetcher;
  readonly createPlayer: PlayerFactory;
  readonly scan: (video: HTMLVideoElement, signal: AbortSignal) => Promise<string | null>;
  readonly now: () => number;
  readonly redirectUri: string;
  readonly search: string;
  readonly navigate: (url: string) => void;
  readonly clearSearch: () => void;
}

function element<Kind extends HTMLElement>(document: Document, id: string): Kind {
  const found: HTMLElement | null = document.getElementById(id);
  if (found === null) {
    throw new Error(`Missing element: ${id}`);
  }
  return found as Kind;
}

const errorText = (error: unknown): string => (error instanceof Error ? error.message : String(error));

async function finishLogin(env: Environment): Promise<void> {
  const pending: PendingLogin | null = takePendingLogin(env.storage);
  const clientId: string | null = loadClientId(env.storage);
  env.clearSearch();
  if (pending === null || clientId === null) {
    return;
  }
  const code: string = codeFromCallback(env.search, pending.state);
  const tokens: Tokens = await exchangeCode(env.fetcher, clientId, env.redirectUri, code, pending.verifier, env.now());
  saveTokens(env.storage, tokens);
}

async function beginLogin(env: Environment, clientId: string): Promise<void> {
  const pending: PendingLogin = { verifier: randomText(64), state: randomText(16) };
  saveClientId(env.storage, clientId);
  savePendingLogin(env.storage, pending);
  const challenge: string = await codeChallenge(pending.verifier);
  env.navigate(authorizationUrl(clientId, env.redirectUri, challenge, pending.state));
}

function showSetup(env: Environment): void {
  const form: HTMLFormElement = element<HTMLFormElement>(env.document, "setup");
  const input: HTMLInputElement = element<HTMLInputElement>(env.document, "client-id");
  element(env.document, "player").hidden = true;
  element(env.document, "redirect-uri").textContent = env.redirectUri;
  input.value = loadClientId(env.storage) ?? "";
  form.hidden = false;
  form.onsubmit = (event: Event): void => {
    event.preventDefault();
    void beginLogin(env, input.value.trim());
  };
}

async function showPlayer(env: Environment): Promise<void> {
  const scan: HTMLButtonElement = element<HTMLButtonElement>(env.document, "scan");
  const toggle: HTMLButtonElement = element<HTMLButtonElement>(env.document, "toggle");
  const cancel: HTMLButtonElement = element<HTMLButtonElement>(env.document, "cancel");
  const video: HTMLVideoElement = element<HTMLVideoElement>(env.document, "camera");
  const record: HTMLElement = element(env.document, "record");
  const status: HTMLElement = element(env.document, "status");
  let deviceId: string | null = null;
  let cardUri: string | null = null;
  let started: boolean = false;
  let scanning: AbortController | null = null;

  const showScanning = (active: boolean): void => {
    video.hidden = !active;
    cancel.hidden = !active;
    record.hidden = active;
    scan.hidden = active;
    toggle.hidden = active || cardUri === null;
  };

  const showPlaying = (playing: boolean): void => {
    record.classList.toggle("playing", playing);
    toggle.textContent = playing ? "Pause" : "Play";
  };

  const startCard = async (): Promise<void> => {
    if (deviceId === null || cardUri === null) {
      return;
    }
    const token: string = await accessToken(env.storage, env.fetcher, env.now());
    await startTrack(env.fetcher, token, deviceId, cardUri);
    started = true;
  };

  element(env.document, "setup").hidden = true;
  element(env.document, "player").hidden = false;
  showScanning(false);
  showPlaying(false);
  scan.disabled = true;
  scan.textContent = "Scan card";
  status.textContent = "Connecting to Spotify…";

  const player: SdkPlayer = await env.createPlayer({
    name: "Songer",
    enableMediaSession: false,
    getOAuthToken: (callback: (token: string) => void): void => {
      accessToken(env.storage, env.fetcher, env.now()).then(callback, (error: unknown): void => {
        status.textContent = errorText(error);
        if (error instanceof LoginExpiredError) {
          clearTokens(env.storage);
          showSetup(env);
        }
      });
    },
  });

  player.addListener("ready", (event: SdkEvent | null): void => {
    deviceId = event?.device_id ?? null;
    scan.disabled = deviceId === null;
    status.textContent = "Ready.";
  });
  player.addListener("not_ready", (): void => {
    scan.disabled = true;
    status.textContent = "Connection lost. Waiting…";
  });
  player.addListener("player_state_changed", (event: SdkEvent | null): void => {
    if (event?.paused !== undefined && started && scanning === null) {
      showPlaying(!event.paused);
      status.textContent = event.paused ? "Paused." : "Playing.";
    }
  });
  player.addListener("autoplay_failed", (): void => {
    status.textContent = "Tap Play.";
  });
  for (const name of ERROR_EVENTS) {
    player.addListener(name, (event: SdkEvent | null): void => {
      status.textContent = `${name.replace("_", " ")}: ${event?.message ?? "unknown"}`;
    });
  }

  scan.onclick = async (): Promise<void> => {
    const controller: AbortController = new AbortController();
    scanning = controller;
    try {
      await player.activateElement();
      if (started) {
        await player.pause();
      }
      showPlaying(false);
      showScanning(true);
      status.textContent = "Point the camera at a card.";
      const uri: string | null = await env.scan(video, controller.signal);
      if (uri === null) {
        status.textContent = "";
        return;
      }
      cardUri = uri;
      started = false;
      scan.textContent = "Next card";
      status.textContent = "Starting…";
      scanning = null;
      showScanning(false);
      await startCard();
    } catch (error: unknown) {
      status.textContent = errorText(error);
    } finally {
      scanning = null;
      showScanning(false);
    }
  };
  cancel.onclick = (): void => scanning?.abort();
  toggle.onclick = async (): Promise<void> => {
    try {
      await player.activateElement();
      if (started) {
        await player.togglePlay();
      } else {
        await startCard();
      }
    } catch (error: unknown) {
      status.textContent = errorText(error);
    }
  };
  element<HTMLButtonElement>(env.document, "forget").onclick = (): void => {
    scanning?.abort();
    player.disconnect();
    clearTokens(env.storage);
    status.textContent = "";
    showSetup(env);
  };

  if (!(await player.connect())) {
    status.textContent = "Could not connect to Spotify.";
  }
}

export async function startApp(env: Environment): Promise<void> {
  const status: HTMLElement = element(env.document, "status");
  try {
    const query: URLSearchParams = new URLSearchParams(env.search);
    if (query.has("code") || query.has("error")) {
      await finishLogin(env);
    }
    if (loadTokens(env.storage) === null) {
      showSetup(env);
    } else {
      await showPlayer(env);
    }
  } catch (error: unknown) {
    showSetup(env);
    status.textContent = errorText(error);
  }
}
