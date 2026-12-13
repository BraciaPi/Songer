import type { Fetcher } from "./auth";

const PLAY_URL: string = "https://api.spotify.com/v1/me/player/play";

export async function startTrack(fetcher: Fetcher, token: string, deviceId: string, trackUri: string): Promise<void> {
  const response: Response = await fetcher(`${PLAY_URL}?device_id=${encodeURIComponent(deviceId)}`, {
    method: "PUT",
    headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
    body: JSON.stringify({ uris: [trackUri] }),
  });
  if (!response.ok) {
    throw new Error(`Spotify could not start the song (${response.status}). Tap Play to retry.`);
  }
}
