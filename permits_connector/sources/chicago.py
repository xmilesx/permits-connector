"""Chicago Building Permits, data.cityofchicago.org dataset ydr8-5enu."""

from .. import http
from ..mask import mask_name, scrub_text
from ..query import clean_text, parse_address
from ..schema import Permit, days_between, iso, parse_date, to_float
from ..status import normalize_status
from . import socrata

DOMAIN, DATASET = "data.cityofchicago.org", "ydr8-5enu"
NAME = "Chicago"
SOURCE = "Chicago Building Permits (data.cityofchicago.org/ydr8-5enu)"
DAYS_BASIS = "application start to issue"
DAYS_AVAILABLE = True


def _where(f, extra=None):
    parts = list(extra or [])
    if f.address:
        number, core = parse_address(f.address)
        if number:
            parts.append(f"street_number = '{socrata.esc(number)}'")
        if core:
            parts.append(f"upper(street_name) like '%{socrata.esc(core)}%'")
    if f.zip_code:
        raise ValueError("Chicago data has no ZIP column. Use address, ward or permit_type instead.")
    if f.area:
        parts.append(f"ward = '{socrata.esc(clean_text(f.area))}'")
    if f.permit_type:
        t = socrata.esc(clean_text(f.permit_type))
        parts.append(f"(upper(permit_type) like '%{t}%' or upper(work_type) like '%{t}%')")
    if f.date_from:
        parts.append(f"issue_date >= '{f.date_from.isoformat()}T00:00:00'")
    if f.date_to:
        parts.append(f"issue_date <= '{f.date_to.isoformat()}T23:59:59'")
    return " AND ".join(parts) if parts else None


def to_permit(row) -> Permit:
    start = parse_date(row.get("application_start_date"))
    issued = parse_date(row.get("issue_date"))
    days = None
    if row.get("processing_time") not in (None, ""):
        try:
            days = int(float(row["processing_time"]))
        except ValueError:
            days = None
    if days is None:
        days = days_between(start, issued)
    if days is not None and days < 0:
        days = None
    addr = " ".join(str(row.get(k) or "").strip() for k in ("street_number", "street_direction", "street_name")).strip()
    owners = [row.get(f"contact_{i}_name") for i in range(1, 4) if row.get(f"contact_{i}_type") == "OWNER"]
    contractors = [row.get(f"contact_{i}_name") for i in range(1, 16)
                   if "CONTRACTOR" in str(row.get(f"contact_{i}_type") or "")][:3]
    return Permit(
        city="chicago",
        permit_id=str(row.get("permit_") or row.get("id")),
        permit_type=row.get("permit_type"),
        work_type=row.get("work_type"),
        status=normalize_status(row.get("permit_status")) if row.get("permit_status") else ("issued" if issued else "other"),
        status_raw=row.get("permit_status"),
        address=addr or None,
        area=(f"Ward {row['ward']}" if row.get("ward") else None),
        application_date=iso(start),
        issue_date=iso(issued),
        days_to_issue=days,
        days_basis=DAYS_BASIS if days is not None else None,
        description=scrub_text(row.get("work_description")),
        estimated_cost=to_float(row.get("reported_cost")),
        fees_paid=to_float(row.get("subtotal_paid")),
        applicant_masked=mask_name("; ".join(c for c in contractors if c)) if contractors else None,
        owner_masked=mask_name("; ".join(o for o in owners if o)) if owners else None,
        latitude=to_float(row.get("latitude")),
        longitude=to_float(row.get("longitude")),
        source=SOURCE,
    )


SELECT = ("id,permit_,permit_status,permit_type,work_type,review_type,application_start_date,issue_date,processing_time,"
          "street_number,street_direction,street_name,work_description,subtotal_paid,reported_cost,ward,latitude,longitude,"
          "contact_1_type,contact_1_name,contact_2_type,contact_2_name,contact_3_type,contact_3_name,"
          "contact_4_type,contact_4_name,contact_5_type,contact_5_name")


def search(f, limit):
    params = {"$select": SELECT, "$order": "issue_date DESC", "$limit": limit}
    w = _where(f)
    if w:
        params["$where"] = w
    return [to_permit(r) for r in socrata.fetch(DOMAIN, DATASET, params)]


def lookup(permit_id):
    pid = socrata.esc(clean_text(permit_id))
    rows = socrata.fetch(DOMAIN, DATASET, {"$select": SELECT, "$where": f"permit_ = '{pid}'", "$limit": 5})
    return [to_permit(r) for r in rows]


def timing_rows(f, limit):
    """Return (rows, truncated). Each row: {'type', 'days', 'issue_date'}."""
    params = {
        "$select": "permit_type,processing_time,application_start_date,issue_date",
        "$order": "issue_date DESC", "$limit": limit,
    }
    extra = ["processing_time is not null"]
    w = _where(f, extra)
    params["$where"] = w
    rows = socrata.fetch(DOMAIN, DATASET, params)
    out = []
    for r in rows:
        try:
            days = int(float(r["processing_time"]))
        except (KeyError, ValueError):
            continue
        out.append({"type": r.get("permit_type") or "UNKNOWN", "days": days, "issue_date": parse_date(r.get("issue_date"))})
    return out, len(rows) >= limit


def counts(f, granularity):
    unit = "date_trunc_ym" if granularity == "month" else "date_trunc_y"
    params = {"$select": f"{unit}(issue_date) as period, count(*) as n", "$group": "period", "$order": "period", "$limit": 5000}
    w = _where(f)
    if w:
        params["$where"] = w
    out = {}
    for r in socrata.fetch(DOMAIN, DATASET, params):
        d = parse_date(r.get("period"))
        if d:
            key = d.strftime("%Y-%m") if granularity == "month" else d.strftime("%Y")
            out[key] = int(r["n"])
    return out
