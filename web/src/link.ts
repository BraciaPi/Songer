const TRACK_LINK: RegExp = /^https:\/\/open\.spotify\.com\/(?:intl-[a-z-]+\/)?track\/([A-Za-z0-9]{22})(?:\?.*)?$/;

export function trackUri(text: string): string | null {
  const id: string | undefined = TRACK_LINK.exec(text.trim())?.[1];
  return id === undefined ? null : `spotify:track:${id}`;
}
