from collections.abc import Sequence
from pathlib import Path

import segno
from PIL import Image
from reportlab.lib.colors import Color, HexColor, white
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from songer import layout
from songer.models import Song

FONT_DIRECTORY: Path = Path("C:/Windows/Fonts")
REGULAR_FONT: str = "Arial"
BOLD_FONT: str = "Arial-Bold"
QR_PANEL_MM: float = 30.7
QR_PANEL_BOTTOM_MM: float = 14.65
QUIET_MODULES: int = 2
DARK: Color = HexColor("#051f20")
TEAL: Color = HexColor("#068a96")
PURPLE: Color = HexColor("#8a1199")
TEXT_WIDTH_MM: float = 50.0
TEXT_BLOCK_MM: float = 17.0
MAX_TEXT_SIZE: float = 12.0
MIN_TEXT_SIZE: float = 6.0
YEAR_SIZE: float = 36.0
LINE_SPACING: float = 1.2


def _register_fonts() -> None:
    pdfmetrics.registerFont(TTFont(REGULAR_FONT, str(FONT_DIRECTORY / "arial.ttf")))
    pdfmetrics.registerFont(TTFont(BOLD_FONT, str(FONT_DIRECTORY / "arialbd.ttf")))


def fit_text(text: str, font: str, width: float, height: float) -> tuple[float, list[str]]:
    size: float = MAX_TEXT_SIZE
    while True:
        lines: list[str] = simpleSplit(text, font, size, width)
        fits_width: bool = all(pdfmetrics.stringWidth(line, font, size) <= width for line in lines)
        if (fits_width and len(lines) * size * LINE_SPACING <= height) or size <= MIN_TEXT_SIZE:
            return size, lines
        size -= 0.5


def _draw_text_block(canvas: Canvas, text: str, font: str, center_x: float, center_y: float) -> None:
    size, lines = fit_text(text, font, TEXT_WIDTH_MM * mm, TEXT_BLOCK_MM * mm)
    leading: float = size * LINE_SPACING
    baseline: float = center_y + (len(lines) - 1) * leading / 2 - size * 0.35
    canvas.setFont(font, size)
    for number, line in enumerate(lines):
        canvas.drawCentredString(center_x, baseline - number * leading, line)


def _draw_qr_panel(canvas: Canvas, url: str, left: float, bottom: float) -> None:
    matrix: tuple[bytearray, ...] = segno.make(url, error="m", micro=False).matrix
    module: float = QR_PANEL_MM * mm / (len(matrix) + 2 * QUIET_MODULES)
    canvas.setFillColor(white)
    canvas.roundRect(left, bottom, QR_PANEL_MM * mm, QR_PANEL_MM * mm, 2 * mm, stroke=0, fill=1)
    canvas.setFillColor(DARK)
    path = canvas.beginPath()
    for row_number, row in enumerate(matrix):
        for column_number, dark in enumerate(row):
            if dark:
                path.rect(
                    left + (QUIET_MODULES + column_number) * module,
                    bottom + (QUIET_MODULES + len(matrix) - 1 - row_number) * module,
                    module,
                    module,
                )
    canvas.drawPath(path, stroke=0, fill=1)


def _draw_front(canvas: Canvas, song: Song, position: layout.Position, logo: ImageReader) -> None:
    size: float = layout.CARD_MM * mm
    canvas.drawImage(logo, position.x_mm * mm, position.y_mm * mm, size, size)
    left: float = (position.x_mm + (layout.CARD_MM - QR_PANEL_MM) / 2) * mm
    _draw_qr_panel(canvas, song.url, left, (position.y_mm + QR_PANEL_BOTTOM_MM) * mm)


def _draw_frame(canvas: Canvas, position: layout.Position, inset_mm: float, color: Color) -> None:
    side: float = (layout.CARD_MM - 2 * inset_mm) * mm
    canvas.setStrokeColor(color)
    canvas.setLineWidth(0.8)
    canvas.roundRect((position.x_mm + inset_mm) * mm, (position.y_mm + inset_mm) * mm, side, side, 3 * mm)


def _draw_back(canvas: Canvas, song: Song, position: layout.Position) -> None:
    center_x: float = (position.x_mm + layout.CARD_MM / 2) * mm
    center_y: float = (position.y_mm + layout.CARD_MM / 2) * mm
    size: float = layout.CARD_MM * mm
    canvas.setFillColor(DARK)
    canvas.rect(position.x_mm * mm, position.y_mm * mm, size, size, stroke=0, fill=1)
    _draw_frame(canvas, position, 3.0, TEAL)
    _draw_frame(canvas, position, 4.5, PURPLE)
    canvas.setFillColor(white)
    _draw_text_block(canvas, song.artist, REGULAR_FONT, center_x, center_y + 18.5 * mm)
    canvas.setFont(BOLD_FONT, YEAR_SIZE)
    canvas.drawCentredString(center_x, center_y - YEAR_SIZE * 0.35, str(song.year))
    _draw_text_block(canvas, song.title, BOLD_FONT, center_x, center_y - 18.5 * mm)


def _draw_cut_lines(canvas: Canvas) -> None:
    columns: list[float] = [(layout.MARGIN_X_MM + n * layout.CARD_MM) * mm for n in range(layout.COLUMNS + 1)]
    rows: list[float] = [(layout.MARGIN_Y_MM + n * layout.CARD_MM) * mm for n in range(layout.ROWS + 1)]
    canvas.saveState()
    canvas.setStrokeGray(0.7)
    canvas.setLineWidth(0.25)
    canvas.grid(columns, rows)
    canvas.restoreState()


def write_cards(path: Path, songs: Sequence[Song], logo_path: Path) -> None:
    _register_fonts()
    with Image.open(logo_path) as image:
        logo: ImageReader = ImageReader(image.convert("RGB"))
    canvas: Canvas = Canvas(str(path), pagesize=(layout.PAGE_WIDTH_MM * mm, layout.PAGE_HEIGHT_MM * mm))
    for page in layout.paginate(songs):
        for index, song in enumerate(page):
            _draw_front(canvas, song, layout.front_position(index), logo)
        _draw_cut_lines(canvas)
        canvas.showPage()
        for index, song in enumerate(page):
            _draw_back(canvas, song, layout.back_position(index))
        canvas.showPage()
    canvas.save()
