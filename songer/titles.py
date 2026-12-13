import re

_EDITION_WORDS: str = r"(?:remaster(?:ed)?|radio edit|single version|album version|mono version|stereo version)"
_DASH_SUFFIX: re.Pattern[str] = re.compile(rf"\s+-\s+[^-]*\b{_EDITION_WORDS}\b.*$", re.IGNORECASE)
_BRACKET_SUFFIX: re.Pattern[str] = re.compile(rf"\s*[\(\[][^\)\]]*\b{_EDITION_WORDS}\b[^\)\]]*[\)\]]", re.IGNORECASE)


def clean_title(title: str) -> str:
    cleaned: str = _BRACKET_SUFFIX.sub("", _DASH_SUFFIX.sub("", title)).strip()
    return cleaned or title
