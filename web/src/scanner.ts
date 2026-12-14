import { trackUri } from "./link";

export interface DetectedCode {
  readonly rawValue: string;
}

export interface CodeDetector {
  detect(source: HTMLVideoElement): Promise<readonly DetectedCode[]>;
}

export interface ScannerDevices {
  readonly openCamera: () => Promise<MediaStream>;
  readonly createDetector: () => CodeDetector;
  readonly wait: () => Promise<void>;
}

interface DetectorWindow extends Window {
  BarcodeDetector?: new (options: { formats: readonly string[] }) => CodeDetector;
}

export function browserDetector(target: Window): CodeDetector {
  const detectorWindow: DetectorWindow = target;
  if (detectorWindow.BarcodeDetector === undefined) {
    throw new Error("This browser cannot read QR codes. Use Chrome on Android.");
  }
  return new detectorWindow.BarcodeDetector({ formats: ["qr_code"] });
}

export async function scanTrack(
  devices: ScannerDevices,
  video: HTMLVideoElement,
  signal: AbortSignal,
): Promise<string | null> {
  const detector: CodeDetector = devices.createDetector();
  const stream: MediaStream = await devices.openCamera();
  try {
    if (signal.aborted) {
      return null;
    }
    video.srcObject = stream;
    await video.play();
    while (!signal.aborted) {
      for (const code of await detector.detect(video)) {
        const uri: string | null = trackUri(code.rawValue);
        if (uri !== null && !signal.aborted) {
          return uri;
        }
      }
      await devices.wait();
    }
    return null;
  } finally {
    for (const track of stream.getTracks()) {
      track.stop();
    }
    video.srcObject = null;
  }
}
