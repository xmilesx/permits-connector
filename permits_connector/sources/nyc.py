"""NYC DOB NOW: Build Approved Permits, data.cityofnewyork.us dataset rbx6-tga4."""

import re

from ..mask import mask_name, scrub_text
from ..query import clean_text, parse_address
from ..schema import Permit, days_between, iso, parse_date, to_float
from ..status import normalize_status
from . import socrata

DOMAIN, DATASET = "data.cityofnewyork.us", "rbx6-tga4"
NAME = "New York City"
SOURCE = "NYC DOB NOW: Build Approved Permits (data.cityofnewyork.us/rbx6-tga4)"
DAYS_BASIS = "plan approval to permit issue"
DAYS_AVAILABLE = True

BOROUGHS = {"MANHATTAN": "Manhattan", "BROOKLYN": "Brooklyn", "QUEENS": "Queens", "BRONX": "Bronx", "THE BRONX": "Bronx",
            "STATEN ISLAND": "Staten Island"}


_ORD = {1: "FIRST", 2: "SECOND", 3: "THIRD", 4: "FOURTH", 5: "FIFTH", 6: "SIXTH", 7: "SEVENTH", 8: "EIGHTH", 9: "NINTH", 10: "TENTH"}


def _nyc_street(core: str, address: str) -> str:
    """NYC spells numbered avenues out (FIFTH AVENUE) but numbered streets as digits (WEST 42 STREET)."""
    words = []
    for w in core.split():
        m = re.fullmatch(r"(\d+)(ST|ND|RD|TH)", w)
        if m:
            n = int(m.group(1))
            w = _ORD.get(n, str(n)) if re.search(r"\bAVE(NUE)?\b", address.upper()) else str(n)
        words.append(w)
    return " ".join(words)


def _where(f, extra=None):
    parts = list(extra or [])
    if f.address:
        number, core = parse_address(f.address)
        if number:
            parts.append(f"house_no = '{socrata.esc(number)}'")
        if core:
            parts.append(f"upper(street_name) like '%{socrata.esc(_nyc_street(core, f.address))}%'")
    if f.zip_code:
        parts.append(f"zip_code = '{socrata.esc(clean_text(f.zip_code))}'")
    if f.area:
        key = clean_text(f.area).replace("''", "")
        if key not in BOROUGHS:
            raise ValueError("For NYC, area must be a borough: Manhattan, Brooklyn, Queens, Bronx or Staten Island.")
        parts.append(f"borough = '{BOROUGHS[key]}'")
    if f.permit_type:
        t = socrata.esc(clean_text(f.permit_type))
        parts.append(f"(upper(work_type) like '%{t}%' or upper(job_description) like '%{t}%')")
    if f.date_from:
        parts.append(f"issued_date >= '{f.date_from.isoformat()}T00:00:00'")
    if f.date_to:
        parts.append(f"issued_date <= '{f.date_to.isoformat()}T23:59:59'")
    return " AND ".join(parts) if parts else None


def to_permit(row) -> Permit:
    approved = parse_date(row.get("approved_date"))
    issued = parse_date(row.get("issued_date"))
    days = days_between(approved, issued)
    if "RENEWAL" in str(row.get("filing_reason") or "").upper():
        days = None  # a renewal is issued long after the original approval; the gap is not a wait
    addr = " ".join(str(row.get(k) or "").strip() for k in ("house_no", "street_name")).strip()
    if row.get("borough"):
        addr = f"{addr}, {row['borough']}"
    applicant = " ".join(str(row.get(k) or "") for k in ("applicant_first_name", "applicant_last_name")).strip()
    return Permit(
        city="nyc",
        permit_id=str(row.get("work_permit") or row.get("job_filing_number")),
        permit_type=row.get("filing_reason"),
        work_type=row.get("work_type"),
        status=normalize_status(row.get("permit_status")),
        status_raw=row.get("permit_status"),
        address=addr or None,
        zip_code=row.get("zip_code"),
        area=row.get("borough"),
        approved_date=iso(approved),
        issue_date=iso(issued),
        days_to_issue=days,
        days_basis=DAYS_BASIS if days is not None else None,
        description=scrub_text(row.get("job_description")),
        estimated_cost=to_float(row.get("estimated_job_costs")),
        applicant_masked=mask_name(applicant) if applicant else mask_name(row.get("applicant_business_name")),
        owner_masked=mask_name(row.get("owner_name") or row.get("owner_business_name")),
        latitude=to_float(row.get("latitude")),
        longitude=to_float(row.get("longitude")),
        source=SOURCE,
    )


SELECT = ("job_filing_number,work_permit,filing_reason,house_no,street_name,borough,work_type,applicant_first_name,"
          "applicant_last_name,applicant_business_name,approved_date,issued_date,job_description,estimated_job_costs,"
          "owner_business_name,owner_name,permit_status,zip_code,latitude,longitude")


def search(f, limit):
    params = {"$select": SELECT, "$order": "issued_date DESC", "$limit": limit}
    w = _where(f)
    if w:
        params["$where"] = w
    return [to_permit(r) for r in socrata.fetch(DOMAIN, DATASET, params)]


def lookup(permit_id):
    pid = socrata.esc(clean_text(permit_id))
    where = f"upper(work_permit) = '{pid}' OR upper(job_filing_number) = '{pid}'"
    rows = socrata.fetch(DOMAIN, DATASET, {"$select": SELECT, "$where": where, "$limit": 10})
    return [to_permit(r) for r in rows]


def timing_rows(f, limit):
    params = {"$select": "work_type,approved_date,issued_date", "$order": "issued_date DESC", "$limit": limit}
    params["$where"] = _where(f, ["approved_date is not null", "issued_date is not null", "upper(filing_reason) not like '%RENEWAL%'"])
    rows = socrata.fetch(DOMAIN, DATASET, params)
    out = []
    for r in rows:
        days = days_between(parse_date(r.get("approved_date")), parse_date(r.get("issued_date")))
        if days is None:
            continue
        out.append({"type": r.get("work_type") or "UNKNOWN", "days": days, "issue_date": parse_date(r.get("issued_date"))})
    return out, len(rows) >= limit


def counts(f, granularity):
    unit = "date_trunc_ym" if granularity == "month" else "date_trunc_y"
    params = {"$select": f"{unit}(issued_date) as period, count(*) as n", "$group": "period", "$order": "period", "$limit": 5000}
    w = _where(f, ["issued_date is not null"])
    params["$where"] = w
    out = {}
    for r in socrata.fetch(DOMAIN, DATASET, params):
        d = parse_date(r.get("period"))
        if d:
            key = d.strftime("%Y-%m") if granularity == "month" else d.strftime("%Y")
            out[key] = int(r["n"])
    return out
