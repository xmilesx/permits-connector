"""Hide personal names in permit records.

Open data lists owners and applicants by name. This tool never passes those
names along. Each word keeps its first letter and the rest is starred, so
"ROSA TESTOVA" becomes "R*** T***". Legal endings such as LLC stay readable
so you can still tell a company from a person.
"""

import re

KEEP = {"LLC", "INC", "CORP", "CO", "LP", "LLP", "LTD", "PLLC", "PC", "NA", "N/A", "&", "AND", "OF", "THE"}

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
_PHONE = re.compile(r"(?<!\d)(\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}(?!\d)")


def _mask_word(word: str) -> str:
    core = word.strip(".,")
    if not core:
        return word
    if core.upper() in KEEP:
        return word
    trail = "," if word.endswith(",") else ""
    return core[0].upper() + "***" + trail


def mask_name(value):
    """Mask one name or a list of names separated by semicolons."""
    if not value:
        return None
    parts = [p.strip() for p in str(value).split(";") if p.strip()]
    masked = []
    for part in parts:
        words = part.split()
        masked.append(" ".join(_mask_word(w) for w in words))
    seen = []
    for m in masked:
        if m not in seen:
            seen.append(m)
    return "; ".join(seen) or None


def scrub_text(value, limit=300):
    """Shorten free text and remove emails and phone numbers."""
    if not value:
        return None
    text = " ".join(str(value).split())
    text = _EMAIL.sub("[email removed]", text)
    text = _PHONE.sub("[phone removed]", text)
    if len(text) > limit:
        text = text[: limit - 3].rstrip() + "..."
    return text
