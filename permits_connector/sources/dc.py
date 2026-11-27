"""DC Building Permits, Open Data DC (ArcGIS FeatureServer, one layer per issue year).

The DC feed has an issue date but no application or approval date, so it cannot
say how long an approval took. This module says so instead of guessing.
"""

import re
from datetime import date, datetime, timezone

from .. import http
from ..mask import mask_name, scrub_text
from ..query import clean_text, parse_address
from ..schema import Permit, iso, parse_date, to_float
from ..status import normalize_status

BASE = "https://maps2.dcgis.dc.gov/dcgis/rest/services/FEEDS/DCRA/FeatureServer"
NAME = "Washington DC"
SOURCE = "DC Building Permits (opendata.dc.gov, DCRA FeatureServer)"
DAYS_BASIS = None
DAYS_AVAILABLE = False

# Fallback if the layer list cannot be read. Discovered at run time when possible.
KNOWN_LAYERS = {2009: 12, 2010: 11, 2011: 10, 2012: 7, 2013: 6, 2014: 5, 2015: 25, 2016: 24, 2017: 37,
                2018: 9, 2019: 8, 2020: 2, 2021: 3, 2022: 14, 2023: 15, 2024: 16, 2025: 17, 2026: 18}
_layers_cache = {}

OUT_FIELDS = ("ISSUE_DATE,PERMIT_ID,PERMIT_TYPE_NAME,PERMIT_SUBTYPE_NAME,PERMIT_CATEGORY_NAME,APPLICATION_STATUS_NAME,"
              "FULL_ADDRESS,DESC_OF_WORK,PERMIT_APPLICANT,FEES_PAID,OWNER_NAME,WARD,LATITUDE,LONGITUDE")


def layers():
    """Map of issue year to layer id."""
    if not _layers_cache:
        try:
            info = http.get_json(BASE, {"f": "json"})
            for lyr in info.get("layers", []):
                m = re.fullmatch(r"Building Permits - (\d{4})", lyr.get("name", ""))
                if m:
                    _layers_cache[int(m.group(1))] = lyr["id"]
        except http.SourceError:
            pass
        if not _layers_cache:
            _layers_cache.update(KNOWN_LAYERS)
    return _layers_cache


def _layer_url(year):
    lm = layers()
    if year not in lm:
        return None
    return f"{BASE}/{lm[year]}/query"


def _years(f, default_back=2):
    today = date.today()
    start = f.date_from.year if f.date_from else today.year - (default_back - 1)
    end = f.date_to.year if f.date_to else today.year
    return list(range(end, start - 1, -1))


def _ts(d, end=False):
    return f"timestamp '{d.isoformat()} {'23:59:59' if end else '00:00:00'}'"


def _where(f, extra=None):
    parts = list(extra or [])
    if f.address:
        number, core = parse_address(f.address)
        pattern = f"{number} " if number else ""
        pattern += f"%{core}%" if core else "%"
        quad = [t for t in clean_text(f.address).replace(",", " ").split() if t in ("NW", "NE", "SW", "SE")]
        if quad:
            pattern += f" {quad[-1]},%"
        parts.append(f"UPPER(FULL_ADDRESS) LIKE '{pattern}'")
    if f.zip_code:
        parts.append(f"FULL_ADDRESS LIKE '%{clean_text(f.zip_code).replace(chr(39), '')}'")
    if f.area:
        w = re.sub(r"(?i)^ward\s*", "", str(f.area)).strip()
        if not w.isdigit():
            raise ValueError("For DC, area must be a ward number from 1 to 8.")
        parts.append(f"WARD = '{int(w)}'")
    if f.permit_type:
        t = clean_text(f.permit_type)
        parts.append("(" + " OR ".join(f"UPPER({c}) LIKE '%{t}%'"
                                         for c in ("PERMIT_TYPE_NAME", "PERMIT_SUBTYPE_NAME", "PERMIT_CATEGORY_NAME")) + ")")
    if f.date_from:
        parts.append(f"ISSUE_DATE >= {_ts(f.date_from)}")
    if f.date_to:
        parts.append(f"ISSUE_DATE <= {_ts(f.date_to, True)}")
    return " AND ".join(parts) if parts else "1=1"


def to_permit(attrs) -> Permit:
    raw_status = attrs.get("APPLICATION_STATUS_NAME")
    ptype = attrs.get("PERMIT_TYPE_NAME")
    sub = attrs.get("PERMIT_SUBTYPE_NAME")
    addr = attrs.get("FULL_ADDRESS")
    zm = re.search(r"\b(\d{5})\s*$", addr or "")
    desc = attrs.get("DESC_OF_WORK")
    if desc and "ospi.dcra.dc.gov" in desc:
        desc = None  # boilerplate link text, no information
    return Permit(
        city="dc",
        permit_id=str(attrs.get("PERMIT_ID")),
        permit_type=ptype,
        work_type=sub if sub and sub != "NA" else None,
        status=normalize_status(raw_status),
        status_raw=raw_status,
        address=addr,
        zip_code=zm.group(1) if zm else None,
        area=(f"Ward {attrs['WARD']}" if attrs.get("WARD") else None),
        issue_date=iso(parse_date(attrs.get("ISSUE_DATE"))),
        description=scrub_text(desc),
        fees_paid=to_float(attrs.get("FEES_PAID")),
        applicant_masked=mask_name(attrs.get("PERMIT_APPLICANT")),
        owner_masked=mask_name(attrs.get("OWNER_NAME")),
        latitude=to_float(attrs.get("LATITUDE")),
        longitude=to_float(attrs.get("LONGITUDE")),
        source=SOURCE,
    )


def _query(url, params):
    data = http.get_json(url, {"f": "json", **params})
    return data.get("features", []) if isinstance(data, dict) else []


def search(f, limit):
    out = []
    where = _where(f)
    for year in _years(f):
        url = _layer_url(year)
        if not url:
            continue
        feats = _query(url, {"where": where, "outFields": OUT_FIELDS, "returnGeometry": "false",
                             "orderByFields": "ISSUE_DATE DESC", "resultRecordCount": min(limit - len(out), 2000)})
        out.extend(to_permit(x["attributes"]) for x in feats)
        if len(out) >= limit:
            break
    return out


def lookup(permit_id):
    pid = clean_text(permit_id).replace("''", "")
    for year in sorted(layers(), reverse=True):
        feats = _query(_layer_url(year), {"where": f"PERMIT_ID = '{pid}'", "outFields": OUT_FIELDS,
                                           "returnGeometry": "false", "resultRecordCount": 10})
        if feats:
            return [to_permit(x["attributes"]) for x in feats]
    return []


def timing_rows(f, limit):
    return [], False


def _month_ranges(start: date, end: date):
    y, m = start.year, start.month
    while (y, m) <= (end.year, end.month):
        first = date(y, m, 1)
        ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)
        last = date.fromordinal(date(ny, nm, 1).toordinal() - 1)
        yield first, last
        y, m = ny, nm


def counts(f, granularity):
    """Count permits per month or year with count-only queries, one per period."""
    today = date.today()
    start = f.date_from or date(today.year - 1, 1, 1)
    end = f.date_to or today
    out = {}
    base = type(f)(**{**f.__dict__, "date_from": None, "date_to": None})
    if granularity == "year":
        periods = [(date(y, 1, 1), date(y, 12, 31), str(y)) for y in range(start.year, end.year + 1)]
    else:
        periods = [(a, b, a.strftime("%Y-%m")) for a, b in _month_ranges(start, end)]
    if len(periods) > 72:
        raise ValueError("DC counts are limited to 72 periods per call. Use a shorter range or yearly counts.")
    for a, b, label in periods:
        a, b = max(a, start), min(b, end)
        url = _layer_url(a.year)
        if not url:
            continue
        where = _where(base, [f"ISSUE_DATE >= {_ts(a)}", f"ISSUE_DATE <= {_ts(b, True)}"])
        data = http.get_json(url, {"f": "json", "where": where, "returnCountOnly": "true"})
        out[label] = out.get(label, 0) + int(data.get("count", 0))
    return out
