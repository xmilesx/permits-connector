"""One record shape for all three cities."""

from dataclasses import dataclass, asdict
from datetime import date, datetime, timezone
from typing import Optional

STATUS_GROUPS = ("in_review", "approved", "issued", "completed", "cancelled", "expired", "suspended", "other")


@dataclass
class Permit:
    city: str                      # "dc", "nyc" or "chicago"
    permit_id: str
    permit_type: Optional[str] = None
    work_type: Optional[str] = None
    status: str = "other"          # one of STATUS_GROUPS
    status_raw: Optional[str] = None
    address: Optional[str] = None
    zip_code: Optional[str] = None
    area: Optional[str] = None     # DC ward, NYC borough, Chicago ward
    application_date: Optional[str] = None
    approved_date: Optional[str] = None
    issue_date: Optional[str] = None
    days_to_issue: Optional[int] = None
    days_basis: Optional[str] = None   # what the day count is measured between
    description: Optional[str] = None
    estimated_cost: Optional[float] = None
    fees_paid: Optional[float] = None
    applicant_masked: Optional[str] = None
    owner_masked: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    source: Optional[str] = None

    def to_dict(self):
        return {k: v for k, v in asdict(self).items() if v is not None}


def parse_date(value) -> Optional[date]:
    """Accept ISO text (Socrata) or epoch milliseconds (ArcGIS). Returns a date or None."""
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value / 1000, tz=timezone.utc).date()
    text = str(value)[:10]
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def iso(d: Optional[date]) -> Optional[str]:
    return d.isoformat() if d else None


def to_float(value) -> Optional[float]:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def days_between(start: Optional[date], end: Optional[date]) -> Optional[int]:
    if not start or not end:
        return None
    n = (end - start).days
    return n if n >= 0 else None
