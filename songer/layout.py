from collections.abc import Sequence
from dataclasses import dataclass
from typing import TypeVar

PAGE_WIDTH_MM: float = 210.0
PAGE_HEIGHT_MM: float = 297.0
CARD_MM: float = 65.0
COLUMNS: int = 3
ROWS: int = 4
CARDS_PER_PAGE: int = COLUMNS * ROWS
MARGIN_X_MM: float = (PAGE_WIDTH_MM - COLUMNS * CARD_MM) / 2
MARGIN_Y_MM: float = (PAGE_HEIGHT_MM - ROWS * CARD_MM) / 2

ItemT = TypeVar("ItemT")


@dataclass(frozen=True)
class Position:
    x_mm: float
    y_mm: float


def paginate(items: Sequence[ItemT]) -> list[Sequence[ItemT]]:
    return [items[start : start + CARDS_PER_PAGE] for start in range(0, len(items), CARDS_PER_PAGE)]


def _position(column: int, row: int) -> Position:
    return Position(MARGIN_X_MM + column * CARD_MM, PAGE_HEIGHT_MM - MARGIN_Y_MM - (row + 1) * CARD_MM)


def front_position(index: int) -> Position:
    row, column = divmod(index, COLUMNS)
    return _position(column, row)


def back_position(index: int) -> Position:
    row, column = divmod(index, COLUMNS)
    return _position(COLUMNS - 1 - column, row)
