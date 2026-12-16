from pathlib import Path

import pypdfium2
import pytest
import segno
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

def test_qr_code_has_a_two_module_white_border(tmp_path: Path) -> None:
    path: Path = tmp_path / "cards.pdf"
    logo: Path = tmp_path / "logo.png"
    Image.new("RGB", (64, 64), "#8a1199").save(logo)
    write_cards(path, songs(1), logo)
    page: Image.Image = pypdfium2.PdfDocument(path)[0].render(scale=8).to_pil().convert("RGB")
    code = zxingcpp.read_barcodes(page)[0]
    left: int = code.position.top_left.x
    middle: int = (code.position.top_left.y + code.position.bottom_left.y) // 2
    modules: int = len(segno.make(songs(1)[0].url, error="m", micro=False).matrix)
    module: float = (code.position.top_right.x - left) / modules

    assert page.getpixel((round(left - 1.5 * module), middle)) == (255, 255, 255)
    assert page.getpixel((round(left - 2.5 * module), middle)) == pytest.approx((138, 17, 153), abs=3)


def test_long_artist_and_title_keep_side_padding(tmp_path: Path) -> None:
    path: Path = tmp_path / "cards.pdf"
    logo: Path = tmp_path / "logo.png"
    Image.new("RGB", (64, 64), "#8a1199").save(logo)
    long_song: Song = Song("Wykonawca " * 6, "Bardzo długi tytuł " * 4, 1980, None, YearCheck.OK, songs(1)[0].url)
    write_cards(path, [long_song], logo)
    text = pypdfium2.PdfDocument(path)[1].get_textpage()
    card_left: float = layout.back_position(0).x_mm
    boxes: list[tuple[float, float, float, float]] = [text.get_rect(n) for n in range(text.count_rects())]

    assert min(box[0] for box in boxes) * 25.4 / 72 >= card_left + 7.5
    assert max(box[2] for box in boxes) * 25.4 / 72 <= card_left + layout.CARD_MM - 7.5


def test_missing_logo_is_reported(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        write_cards(tmp_path / "cards.pdf", songs(1), tmp_path / "logo.webp")
