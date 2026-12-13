import pytest

from songer import layout


def test_paginate_splits_into_full_pages() -> None:
    assert [len(page) for page in layout.paginate(list(range(25)))] == [12, 12, 1]


@pytest.mark.parametrize("index", range(layout.CARDS_PER_PAGE))
def test_back_mirrors_front_for_long_edge_flip(index: int) -> None:
    front: layout.Position = layout.front_position(index)
    back: layout.Position = layout.back_position(index)
    assert back.y_mm == front.y_mm
    assert back.x_mm == pytest.approx(layout.PAGE_WIDTH_MM - front.x_mm - layout.CARD_MM)
