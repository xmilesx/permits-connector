"""Checks all four tools against the real city services. Needs internet.

    python scripts/live_test.py

Prints PASS or FAIL for each check and exits with 1 if any failed. A city's
service being down shows up as FAIL for that city only.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from datetime import date, timedelta

from permits_connector import tools
from permits_connector.mask import KEEP

failures = 0


def check(label, fn):
    global failures
    try:
        ok, detail = fn()
    except Exception as exc:  # report and keep going
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    print(f"{'PASS' if ok else 'FAIL'}  {label}  {detail}")
    failures += 0 if ok else 1


since = (date.today() - timedelta(days=365)).isoformat()


def masked_ok(permits):
    """Every word in a masked name must be one letter plus stars, or a legal ending."""
    for p in permits:
        for k in ("applicant_masked", "owner_masked"):
            for word in re.split(r"[\s;,]+", p.get(k) or ""):
                if word and word.strip(".").upper() not in KEEP and not re.fullmatch(r"\S\*\*\*", word):
                    return False
    return True


for city in ("dc", "nyc", "chicago"):
    def search(city=city):
        r = tools.search_permits(city, permit_type="plumbing", date_from=since, limit=5)
        return r["count_returned"] > 0 and masked_ok(r["permits"]), f"{r['count_returned']} permits"
    check(f"search {city}", search)

    def status(city=city):
        first = tools.search_permits(city, permit_type="plumbing", date_from=since, limit=1)["permits"][0]
        r = tools.permit_status(first["permit_id"], city)
        return len(r["matches"]) >= 1, f"looked up {first['permit_id']}"
    check(f"status {city}", status)

    def times(city=city):
        r = tools.approval_times(city, months_back=6)
        if not r["available"]:
            return city == "dc", "not available (expected for dc)"
        return r["overall"]["n"] > 0, f"n={r['overall']['n']} median={r['overall'].get('median_days')} days"
    check(f"approval times {city}", times)

    def counts(city=city):
        r = tools.permit_counts(city, "month", date_from=(date.today() - timedelta(days=120)).isoformat())
        return r["total"] > 0, f"{r['total']} permits in {len(r['series'])} months"
    check(f"counts {city}", counts)

print("\nAll checks passed." if not failures else f"\n{failures} check(s) failed.")
sys.exit(1 if failures else 0)
