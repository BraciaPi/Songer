import { describe, expect, it } from "vitest";
import { trackUri } from "../src/link";

const ID: string = "0nLiqZ6A27jJri2VCalIUs";

describe("trackUri", () => {
  it.each([
    `https://open.spotify.com/track/${ID}`,
    `https://open.spotify.com/intl-pl/track/${ID}?si=abc`,
    ` https://open.spotify.com/track/${ID}\n`,
  ])("reads a card link: %s", (link: string) => {
    expect(trackUri(link)).toBe(`spotify:track:${ID}`);
  });

  it.each([
    "https://example.com/track/0nLiqZ6A27jJri2VCalIUs",
    `https://open.spotify.com.evil.test/track/${ID}`,
    `https://open.spotify.com/playlist/${ID}`,
    "https://open.spotify.com/track/short",
    "hello",
  ])("ignores other codes: %s", (link: string) => {
    expect(trackUri(link)).toBeNull();
  });
});
