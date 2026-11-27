from . import chicago, dc, nyc

CITIES = {"dc": dc, "nyc": nyc, "chicago": chicago}
ALIASES = {
    "dc": "dc", "washington": "dc", "washington dc": "dc", "washington, dc": "dc", "district of columbia": "dc",
    "nyc": "nyc", "new york": "nyc", "new york city": "nyc", "ny": "nyc",
    "chicago": "chicago", "chi": "chicago",
}


def resolve_city(name: str) -> str:
    key = (name or "").strip().lower()
    if key not in ALIASES:
        raise ValueError(f"Unknown city '{name}'. Use one of: dc, nyc, chicago.")
    return ALIASES[key]
