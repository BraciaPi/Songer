import { JSDOM } from "jsdom";
import { describe, expect, it } from "vitest";
import { loadPlayer, type SdkPlayer, type SdkPlayerOptions } from "../src/sdk";

const options: SdkPlayerOptions = { name: "Songer", enableMediaSession: false, getOAuthToken: () => undefined };

const emptyWindow = (): Window & Record<string, unknown> =>
  new JSDOM("<body></body>").window as unknown as Window & Record<string, unknown>;

describe("loadPlayer", () => {
  it("adds the Spotify script and builds the player when it is ready", async () => {
    const target = emptyWindow();
    const pending: Promise<SdkPlayer> = loadPlayer(target, options);
    expect(target.document.querySelector("script")?.src).toBe("https://sdk.scdn.co/spotify-player.js");
    target["Spotify"] = {
      Player: class {
        readonly received: SdkPlayerOptions;
        constructor(given: SdkPlayerOptions) {
          this.received = given;
        }
      },
    };
    (target["onSpotifyWebPlaybackSDKReady"] as () => void)();
    expect(await pending).toHaveProperty("received", options);
  });

  it("reports a failed download", async () => {
    const target = emptyWindow();
    const pending: Promise<SdkPlayer> = loadPlayer(target, options);
    target.document.querySelector("script")?.onerror?.("error");
    await expect(pending).rejects.toThrow("downloaded");
  });
});
