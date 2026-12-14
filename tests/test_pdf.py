from pathlib import Path

import pypdfium2
import pytest
import zxingcpp
from PIL import Image

from songer import layout
from songer.models import Song, YearCheck
from songer.pdf import write_cards


def songs(count: int) -> list[Song]:
    return [
        Song(f"Zażółć {n}", "Łąka " * 8, 1950 + n, None, YearCheck.OK, f"https://open.spotify.com/track/{n:022d}")
        for n in range(count)
    ]


def test_cards_have_scannable_codes_and_matching_backs(tmp_path: Path) -> None:
    path: Path = tmp_path / "cards.pdf"
    logo: Path = tmp_path / "logo.png"
    Image.new("RGB", (64, 64), "#8a1199").save(logo)
    write_cards(path, songs(13), logo)
    document = pypdfium2.PdfDocument(path)

    assert len(document) == 4
    decoded: set[str] = {
        result.text for result in zxingcpp.read_barcodes(document[0].render(scale=4).to_pil())
    }
    assert decoded == {song.url for song in songs(12)}
    back_text: str = document[1].get_textpage().get_text_bounded()
    assert "Zażółć 11" in back_text
    assert "1961" in back_text
    front: Image.Image = document[0].render(scale=1).to_pil().convert("RGB")
    assert front.getpixel((40, 70)) == pytest.approx((138, 17, 153), abs=3)

    cut_line_x: int = round(layout.MARGIN_X_MM * 72 / 25.4 + layout.CARD_MM * 72 / 25.4)
    assert max(front.crop((cut_line_x - 1, 70, cut_line_x + 2, 71)).getchannel("G").tobytes()) > 80

def test_missing_logo_is_reported(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        write_cards(tmp_path / "cards.pdf", songs(1), tmp_path / "logo.webp")
