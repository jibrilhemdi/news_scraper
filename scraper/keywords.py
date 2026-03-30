# scraper/keywords.py

from typing import List

KEYWORDS: List[str] = [
    "free meals program",
    "free school meals",
    "free nutritious meals program",
    "mbg program",
]


def find_matched_keywords(text: str) -> List[str]:
    """
    Return a list of keywords that appear (case-insensitive) in the text.
    """
    if not text:
        return []

    lowered = text.lower()
    return [kw for kw in KEYWORDS if kw.lower() in lowered]


def is_match(text: str) -> bool:
    """
    Return True if any keyword appears in the text.
    """
    return len(find_matched_keywords(text)) > 0