"""Checks that a quote given by the AI really appears in the user's text."""

import re

MIN_QUOTE_LENGTH = 3


def _normalise(text: str) -> str:
    """Ignore differences that do not matter: case, spacing and quote style."""
    text = text.replace("’", "'").replace("‘", "'")
    text = text.replace("“", '"').replace("”", '"')
    return " ".join(text.casefold().split())


def is_quoted_from(quote: str, sources: list[str]) -> bool:
    """True if the whole quote appears, word for word, inside one source."""
    cleaned = _normalise(quote).strip("\"' .,;:")
    if len(cleaned) < MIN_QUOTE_LENGTH:
        return False

    # The quote may not start or end inside a longer word or number, so "$7"
    # does not match "$75".
    pattern = rf"(?<!\w){re.escape(cleaned)}(?!\w)"
    return any(re.search(pattern, _normalise(source)) for source in sources)
