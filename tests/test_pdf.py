from pathlib import Path

import pypdfium2
import zxingcpp

from songer.models import Song, YearCheck
from songer.pdf import write_cards


def songs(count: int) -> list[Song]:
    return [
        Song(f"Zażółć {n}", "Łąka " * 8, 1950 + n, None, YearCheck.OK, f"https://open.spotify.com/track/{n:022d}")
        for n in range(count)
    ]


def test_cards_have_scannable_codes_and_matching_backs(tmp_path: Path) -> None:
    path: Path = tmp_path / "cards.pdf"
    write_cards(path, songs(13))
    document = pypdfium2.PdfDocument(path)

    assert len(document) == 4
    decoded: set[str] = {
        result.text for result in zxingcpp.read_barcodes(document[0].render(scale=4).to_pil())
    }
    assert decoded == {song.url for song in songs(12)}
    back_text: str = document[1].get_textpage().get_text_bounded()
    assert "Zażółć 11" in back_text
    assert "1961" in back_text
