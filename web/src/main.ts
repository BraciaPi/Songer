import { startApp } from "./app";
import { browserDetector, scanTrack, type ScannerDevices } from "./scanner";
import { loadPlayer, type SdkPlayer, type SdkPlayerOptions } from "./sdk";

const SCAN_INTERVAL_MS: number = 200;

const devices: ScannerDevices = {
  openCamera: (): Promise<MediaStream> =>
    navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" }, audio: false }),
  createDetector: () => browserDetector(window),
  wait: (): Promise<void> => new Promise<void>((resolve) => setTimeout(resolve, SCAN_INTERVAL_MS)),
};

void startApp({
  document,
  storage: localStorage,
  fetcher: (url: string, init: RequestInit): Promise<Response> => fetch(url, init),
  createPlayer: (options: SdkPlayerOptions): Promise<SdkPlayer> => loadPlayer(window, options),
  scan: (video: HTMLVideoElement, signal: AbortSignal): Promise<string | null> => scanTrack(devices, video, signal),
  now: (): number => Date.now(),
  redirectUri: `${location.origin}${location.pathname}`,
  search: location.search,
  navigate: (url: string): void => location.assign(url),
  clearSearch: (): void => history.replaceState(null, "", location.pathname),
});
