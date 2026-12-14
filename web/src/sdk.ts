const SDK_URL: string = "https://sdk.scdn.co/spotify-player.js";

export interface SdkPlayerOptions {
  readonly name: string;
  readonly getOAuthToken: (callback: (token: string) => void) => void;
  readonly enableMediaSession: boolean;
}

export interface SdkEvent {
  readonly device_id?: string;
  readonly message?: string;
  readonly paused?: boolean;
}

export interface SdkPlayer {
  addListener(name: string, listener: (event: SdkEvent | null) => void): boolean;
  connect(): Promise<boolean>;
  activateElement(): Promise<void>;
  togglePlay(): Promise<void>;
  pause(): Promise<void>;
  disconnect(): void;
}

export type PlayerFactory = (options: SdkPlayerOptions) => Promise<SdkPlayer>;

interface SdkWindow extends Window {
  Spotify?: { Player: new (options: SdkPlayerOptions) => SdkPlayer };
  onSpotifyWebPlaybackSDKReady?: () => void;
}

export function loadPlayer(target: Window, options: SdkPlayerOptions): Promise<SdkPlayer> {
  const sdkWindow: SdkWindow = target;
  return new Promise<SdkPlayer>((resolve, reject) => {
    sdkWindow.onSpotifyWebPlaybackSDKReady = (): void => {
      if (sdkWindow.Spotify === undefined) {
        reject(new Error("The Spotify player did not load."));
        return;
      }
      resolve(new sdkWindow.Spotify.Player(options));
    };
    const script: HTMLScriptElement = target.document.createElement("script");
    script.src = SDK_URL;
    script.onerror = (): void => reject(new Error("The Spotify player could not be downloaded."));
    target.document.body.append(script);
  });
}
