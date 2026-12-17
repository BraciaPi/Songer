# Songer

A music timeline card game generator. Each card has a QR code that opens a song in Spotify on the front, and the artist, release year and title on the back.

## Setup (once)

1. In PowerShell, inside this folder:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python -m pip install -e ".[dev]"
   ```

2. Create an app at https://developer.spotify.com/dashboard (your account needs Spotify Premium).
3. Add this redirect URI to the app: `http://127.0.0.1:8888/callback`
4. Save the app's Client ID in a file named `client_id.txt` in this folder.

## Make cards

1. Use a playlist that you own or collaborate on.
2. Import it. A browser window asks you to log in to Spotify.

   ```powershell
   .\.venv\Scripts\songer fetch "https://open.spotify.com/playlist/..."
   ```

3. Open `songs.csv` and review every row where `check` is not empty:

   | `check` | Meaning |
   |---|---|
   | `differs` | MusicBrainz has another year, shown in `musicbrainz_year` |
   | `not found` | MusicBrainz found no confident match |
   | `lookup failed` | MusicBrainz could not be reached |

   `musicbrainz_year` is only a hint and can be wrong too, so confirm doubtful years in another source. MusicBrainz is sometimes too busy to answer, which gives `lookup failed`.

   Put the correct year in the `year` column; that is the one printed. Save as **CSV UTF-8** with `;` as the separator, then close the file.

4. Build the cards. `logo.webp` in this folder is used as the background of the QR side:

   ```powershell
   .\.venv\Scripts\songer build
   ```

`fetch` never overwrites `songs.csv`. Rename or delete it to import again. `build` replaces `cards.pdf`.

## Make a mixed deck without a playlist

1. Write a CSV with the columns `title;artist;year;group`, where `group` is `pl` or `int`. Add more songs than needed as reserves. The quotas are in `songer/finder.py`.
2. Look the songs up on Spotify. A song is taken only if title and artist match. Your years are printed, and MusicBrainz differences are marked in `check`.

   ```powershell
   .\.venv\Scripts\songer find wanted-mix.csv songs-mix.csv
   ```

3. Make a private Spotify playlist of the found songs, then build the cards:

   ```powershell
   .\.venv\Scripts\songer playlist songs-mix.csv "Songer Mix"
   .\.venv\Scripts\songer build-deck songs-mix.csv cards-mix.pdf
   ```

## Print

Print `cards.pdf` double-sided, **flip on the long edge**, at **100 % / actual size**. Test with the first two pages before printing everything, then cut along the grey lines.

## Play

1. Each player or team starts with one card, year side up, as the start of their timeline.
2. Someone scans the next card's QR code and plays the song, keeping the phone screen hidden.
3. The active player says where the song belongs in their timeline.
4. Flip the card. If the year fits, they keep it; otherwise it is discarded.
5. The first to 10 cards wins.

## Checks

```powershell
.\.venv\Scripts\python -m pytest
.\.venv\Scripts\python -m mypy
```

## Phone player

A web app in `web/` that scans a card and plays its song while showing only a spinning record. It needs Spotify Premium and Chrome on Android. Spotify's Developer Policy forbids games and playback without title and cover art, so this is for private use and Spotify may block the developer app.

### Publish

1. Create a public GitHub repository named `Songer`.
2. In the repository, open **Settings → Pages** and set **Source** to **GitHub Actions**.
3. Push the `main` branch. The **Actions** tab shows the deployment.
4. In the Spotify dashboard, add `https://<username>.github.io/Songer/` as a redirect URI. It is case-sensitive and needs the final `/`.

### Install and play

1. Open that address in Chrome on the phone, enter your Client ID and log in.
2. In Chrome's **⋮** menu choose **Add to Home screen**, then **Install**.
3. Tap **Scan card**, allow the camera and point it at a card.
4. Use **Pause** and **Play**, then **Next card**.

### Develop

```powershell
cd web
npm install
npm test
npm run dev
```

To log in on the computer, also add `http://127.0.0.1:5173/` as a redirect URI.
