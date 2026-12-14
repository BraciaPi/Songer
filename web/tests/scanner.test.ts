import { JSDOM } from "jsdom";
import { describe, expect, it } from "vitest";
import { browserDetector, type DetectedCode, type ScannerDevices, scanTrack } from "../src/scanner";

const LINK: string = "https://open.spotify.com/track/0nLiqZ6A27jJri2VCalIUs";

interface Rig {
  readonly devices: ScannerDevices;
  readonly video: HTMLVideoElement;
  readonly stopped: () => number;
}

function rig(frames: DetectedCode[][], onWait: () => void): Rig {
  let stopped: number = 0;
  const video = { play: async (): Promise<void> => undefined, srcObject: null } as unknown as HTMLVideoElement;
  const stream = { getTracks: () => [{ stop: () => (stopped += 1) }] } as unknown as MediaStream;
  return {
    video,
    stopped: () => stopped,
    devices: {
      openCamera: async () => stream,
      createDetector: () => ({ detect: async () => frames.shift() ?? [] }),
      wait: async () => onWait(),
    },
  };
}

describe("scanTrack", () => {
  it("skips unrelated codes, returns the track and stops the camera", async () => {
    const { devices, video, stopped } = rig([[], [{ rawValue: "junk" }], [{ rawValue: LINK }]], () => undefined);
    expect(await scanTrack(devices, video, new AbortController().signal)).toBe("spotify:track:0nLiqZ6A27jJri2VCalIUs");
    expect(stopped()).toBe(1);
    expect(video.srcObject).toBeNull();
  });

  it("stops the camera when cancelled", async () => {
    const controller: AbortController = new AbortController();
    const { devices, video, stopped } = rig([], () => controller.abort());
    expect(await scanTrack(devices, video, controller.signal)).toBeNull();
    expect(stopped()).toBe(1);
  });

  it("stops the camera when reading fails", async () => {
    const { devices, video, stopped } = rig([], () => undefined);
    const broken: ScannerDevices = {
      ...devices,
      createDetector: () => ({ detect: async () => Promise.reject(new Error("broken")) }),
    };
    await expect(scanTrack(broken, video, new AbortController().signal)).rejects.toThrow("broken");
    expect(stopped()).toBe(1);
  });
});

describe("browserDetector", () => {
  it("explains an unsupported browser", () => {
    expect(() => browserDetector(new JSDOM("").window as unknown as Window)).toThrow("Chrome on Android");
  });
});
