"""Turn user text into safe filter pieces."""

import re

SUFFIX = {
    "AVENUE": "AVE", "STREET": "ST", "ROAD": "RD", "BOULEVARD": "BLVD", "DRIVE": "DR",
    "PLACE": "PL", "COURT": "CT", "LANE": "LN", "TERRACE": "TER", "PARKWAY": "PKWY",
    "HIGHWAY": "HWY", "CIRCLE": "CIR", "SQUARE": "SQ", "WAY": "WAY",
}
SUFFIX_ALL = set(SUFFIX) | set(SUFFIX.values())
DIRECTION = {
    "NORTH": "N", "SOUTH": "S", "EAST": "E", "WEST": "W",
    "NORTHWEST": "NW", "NORTHEAST": "NE", "SOUTHWEST": "SW", "SOUTHEAST": "SE",
}
DIRECTION_ALL = set(DIRECTION) | set(DIRECTION.values())

_SAFE = re.compile(r"[^A-Z0-9 &/\-.,']")


def clean_text(value: str) -> str:
    """Upper-case and strip anything that is not plain text. Quotes are doubled for SQL-style filters."""
    text = _SAFE.sub("", str(value or "").upper()).strip()
    return text.replace("'", "''")


def parse_address(address: str):
    """Split '1350 Pennsylvania Ave NW' into (number, core street name).

    The core drops street suffixes and directions, because the three cities
    spell those differently (AVE vs AVENUE, NE vs NORTHEAST).
    """
    text = clean_text(address).replace("''", "")
    tokens = text.replace(",", " ").split()
    number = None
    if tokens and re.fullmatch(r"\d+[A-Z]?", tokens[0]):
        number = tokens.pop(0)
    core = [t for t in tokens if t not in SUFFIX_ALL and t not in DIRECTION_ALL]
    if not core:  # e.g. "North Avenue": keep the words so we still match something
        core = tokens
    return number, " ".join(core)
