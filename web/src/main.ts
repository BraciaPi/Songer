import { startApp } from "./app";
import { loadPlayer, type SdkPlayer, type SdkPlayerOptions } from "./sdk";

void startApp({
  document,
  storage: localStorage,
  fetcher: (url: string, init: RequestInit): Promise<Response> => fetch(url, init),
  createPlayer: (options: SdkPlayerOptions): Promise<SdkPlayer> => loadPlayer(window, options),
  now: (): number => Date.now(),
  redirectUri: `${location.origin}${location.pathname}`,
  search: location.search,
  navigate: (url: string): void => location.assign(url),
  clearSearch: (): void => history.replaceState(null, "", location.pathname),
});
