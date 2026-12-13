import type { Tokens } from "./auth";

const CLIENT_ID_KEY: string = "songer.clientId";
const TOKENS_KEY: string = "songer.tokens";
const PENDING_KEY: string = "songer.pendingLogin";

export interface PendingLogin {
  readonly verifier: string;
  readonly state: string;
}

function loadJson<Value>(storage: Storage, key: string): Value | null {
  const text: string | null = storage.getItem(key);
  return text === null ? null : (JSON.parse(text) as Value);
}

export const loadClientId = (storage: Storage): string | null => storage.getItem(CLIENT_ID_KEY);

export const saveClientId = (storage: Storage, clientId: string): void => storage.setItem(CLIENT_ID_KEY, clientId);

export const loadTokens = (storage: Storage): Tokens | null => loadJson<Tokens>(storage, TOKENS_KEY);

export const saveTokens = (storage: Storage, tokens: Tokens): void =>
  storage.setItem(TOKENS_KEY, JSON.stringify(tokens));

export const clearTokens = (storage: Storage): void => storage.removeItem(TOKENS_KEY);

export const savePendingLogin = (storage: Storage, pending: PendingLogin): void =>
  storage.setItem(PENDING_KEY, JSON.stringify(pending));

export function takePendingLogin(storage: Storage): PendingLogin | null {
  const pending: PendingLogin | null = loadJson<PendingLogin>(storage, PENDING_KEY);
  storage.removeItem(PENDING_KEY);
  return pending;
}
