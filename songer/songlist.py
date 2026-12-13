import csv
from collections.abc import Sequence
from pathlib import Path

from songer.models import Song, YearCheck

COLUMNS: tuple[str, ...] = ("title", "artist", "year", "musicbrainz_year", "check", "url")
DELIMITER: str = ";"
ENCODING: str = "utf-8-sig"


class SongListError(Exception):
    pass


def write_songs(path: Path, songs: Sequence[Song]) -> None:
    try:
        with path.open("x", encoding=ENCODING, newline="") as file:
            writer = csv.writer(file, delimiter=DELIMITER)
            writer.writerow(COLUMNS)
            for song in songs:
                writer.writerow(
                    (
                        song.title,
                        song.artist,
                        song.year,
                        "" if song.musicbrainz_year is None else song.musicbrainz_year,
                        song.check.value,
                        song.url,
                    )
                )
    except FileExistsError as error:
        raise SongListError(f"{path} already exists. Rename or delete it first.") from error


def _parse_row(row: dict[str, str | None], line: int) -> Song:
    values: dict[str, str] = {column: (row.get(column) or "").strip() for column in COLUMNS}
    for column in ("title", "artist", "year", "url"):
        if not values[column]:
            raise SongListError(f"Line {line}: '{column}' is empty.")
    try:
        year: int = int(values["year"])
        found: int | None = int(values["musicbrainz_year"]) if values["musicbrainz_year"] else None
        check: YearCheck = YearCheck(values["check"])
    except ValueError as error:
        raise SongListError(f"Line {line}: {error}") from error
    return Song(values["title"], values["artist"], year, found, check, values["url"])


def read_songs(path: Path) -> list[Song]:
    try:
        with path.open("r", encoding=ENCODING, newline="") as file:
            reader: csv.DictReader[str] = csv.DictReader(file, delimiter=DELIMITER)
            missing: set[str] = set(COLUMNS) - set(reader.fieldnames or ())
            if missing:
                raise SongListError(f"{path} lacks columns: {', '.join(sorted(missing))}")
            return [_parse_row(row, reader.line_num) for row in reader]
    except FileNotFoundError as error:
        raise SongListError(f"{path} not found. Run 'songer fetch' first.") from error
    except UnicodeDecodeError as error:
        raise SongListError(f"{path} is not UTF-8. In Excel, save it as 'CSV UTF-8'.") from error
