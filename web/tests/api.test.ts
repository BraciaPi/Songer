import { describe, expect, it } from "vitest";
import { startTrack } from "../src/api";

describe("startTrack", () => {
  it("starts the track on the given device", async () => {
    const calls: [string, RequestInit][] = [];
    await startTrack(
      async (url: string, init: RequestInit): Promise<Response> => {
        calls.push([url, init]);
        return new Response(null, { status: 204 });
      },
      "token",
      "device",
      "spotify:track:x",
    );
    expect(calls[0]?.[0]).toContain("device_id=device");
    expect(calls[0]?.[1].body).toBe('{"uris":["spotify:track:x"]}');
  });

  it("reports a refusal", async () => {
    await expect(startTrack(async () => new Response(null, { status: 403 }), "t", "d", "u")).rejects.toThrow("403");
  });
});
