"""The four things Claude can ask for. Plain functions, no MCP needed to call them."""

from datetime import date, timedelta
from typing import Optional

from . import stats
from .filters import Filters
from .sources import CITIES, resolve_city

MAX_RESULTS = 100
TIMING_SAMPLE = 5000


def _date(value, name):
    if value in (None, ""):
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        raise ValueError(f"{name} must look like 2025-01-31")


def _filters(address=None, zip_code=None, area=None, permit_type=None, date_from=None, date_to=None):
    return Filters(address=address or None, zip_code=str(zip_code) if zip_code else None, area=str(area) if area else None,
                   permit_type=permit_type or None, date_from=_date(date_from, "date_from"), date_to=_date(date_to, "date_to"))


def search_permits(city: str, address: Optional[str] = None, zip_code: Optional[str] = None, area: Optional[str] = None,
                   permit_type: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None,
                   limit: int = 20):
    """Find issued permits by address or area. Newest first."""
    key = resolve_city(city)
    f = _filters(address, zip_code, area, permit_type, date_from, date_to)
    if not any([f.address, f.zip_code, f.area, f.permit_type]):
        raise ValueError("Give at least one of address, zip_code, area or permit_type.")
    limit = max(1, min(int(limit), MAX_RESULTS))
    permits = CITIES[key].search(f, limit)
    return {
        "city": key,
        "source": CITIES[key].SOURCE,
        "count_returned": len(permits),
        "limit": limit,
        "note": "Names are masked. Days to issue is measured " + (CITIES[key].DAYS_BASIS or "n/a: this city's data has no start date") + ".",
        "permits": [p.to_dict() for p in permits],
    }


def permit_status(permit_id: str, city: Optional[str] = None):
    """Look up one permit by its number. If city is left out, all three are tried."""
    if not permit_id or not str(permit_id).strip():
        raise ValueError("permit_id is required.")
    keys = [resolve_city(city)] if city else list(CITIES)
    found = []
    errors = {}
    for key in keys:
        try:
            found.extend(CITIES[key].lookup(str(permit_id).strip()))
        except Exception as exc:  # one city being down should not hide the others
            errors[key] = str(exc)
    result = {"permit_id": permit_id, "matches": [p.to_dict() for p in found]}
    if errors:
        result["errors"] = errors
    if not found and not errors:
        result["note"] = ("No match. The open data lists issued permits only, so an application that has not been issued "
                          "will not appear here.")
    return result


def approval_times(city: str, permit_type: Optional[str] = None, address: Optional[str] = None, zip_code: Optional[str] = None,
                   area: Optional[str] = None, months_back: int = 24, date_from: Optional[str] = None,
                   date_to: Optional[str] = None):
    """How long permits took, from each city's own start and end dates."""
    key = resolve_city(city)
    mod = CITIES[key]
    if not mod.DAYS_AVAILABLE:
        return {
            "city": key, "available": False,
            "reason": ("DC's open data lists the issue date but no application or approval date, so the time it took to "
                       "approve a permit cannot be worked out from it. Counts over time are available."),
        }
    f = _filters(address, zip_code, area, permit_type, date_from, date_to)
    if not f.date_from:
        f.date_from = date.today() - timedelta(days=30 * max(1, int(months_back)))
    rows, truncated = mod.timing_rows(f, TIMING_SAMPLE)
    result = {
        "city": key, "available": True,
        "measured": mod.DAYS_BASIS,
        "window_from": f.date_from.isoformat(),
        "overall": stats.summarize([r["days"] for r in rows]),
        "by_type": stats.by_type(rows),
        "sample_is_newest_only": truncated,
        "caveats": [],
    }
    if truncated:
        result["caveats"].append(f"Hit the {TIMING_SAMPLE} record cap, so this covers the newest {TIMING_SAMPLE} permits that match, not the whole window.")
    if key == "nyc":
        result["caveats"].append("NYC data has no filing date. The days run from plan approval to permit issue, so they leave out review time before approval. Renewals are left out.")
    if key == "chicago":
        result["caveats"].append("Chicago's own processing_time figure is used: days from application start to issue. Chicago defines application start as the date the city began reviewing the application.")
    result["caveats"].append("Only permits that were issued appear in the open data. Applications still waiting or turned down are missing, so real waits run longer than these numbers.")
    if result["overall"]["n"] < 30:
        result["caveats"].append("Fewer than 30 permits matched. Treat these numbers as a rough guide.")
    return result


def permit_counts(city: str, granularity: str = "month", permit_type: Optional[str] = None, address: Optional[str] = None,
                  zip_code: Optional[str] = None, area: Optional[str] = None, date_from: Optional[str] = None,
                  date_to: Optional[str] = None):
    """How many permits were issued per month or per year."""
    key = resolve_city(city)
    if granularity not in ("month", "year"):
        raise ValueError("granularity must be 'month' or 'year'.")
    f = _filters(address, zip_code, area, permit_type, date_from, date_to)
    if not f.date_from:
        today = date.today()
        f.date_from = date(today.year - 1, 1, 1) if granularity == "month" else date(today.year - 4, 1, 1)
    series = CITIES[key].counts(f, granularity)
    periods = [{"period": k, "permits": series[k]} for k in sorted(series)]
    return {"city": key, "granularity": granularity, "from": f.date_from.isoformat(),
            "to": f.date_to.isoformat() if f.date_to else "latest", "total": sum(series.values()), "series": periods}
