import pytest

from songer.titles import clean_title


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Bohemian Rhapsody - Remastered 2011", "Bohemian Rhapsody"),
        ("Heroes - 2017 Remaster", "Heroes"),
        ("Africa (Remastered)", "Africa"),
        ("Creep - Radio Edit", "Creep"),
        ("Don't Stop Me Now", "Don't Stop Me Now"),
        ("Anti-Hero", "Anti-Hero"),
        ("Zombie - Live", "Zombie - Live"),
    ],
)
def test_clean_title(raw: str, expected: str) -> None:
    assert clean_title(raw) == expected
