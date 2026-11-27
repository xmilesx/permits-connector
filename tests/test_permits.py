import datetime
import unittest
from unittest import mock

from permits_connector import http, stats, tools
from permits_connector.mask import mask_name, scrub_text
from permits_connector.query import parse_address
from permits_connector.schema import parse_date
from permits_connector.status import normalize_status
from permits_connector.sources import dc, resolve_city

from . import fixtures


class Recorder:
    """Stands in for http.get_json and remembers what was asked."""

    def __init__(self, responder):
        self.calls = []
        self.responder = responder

    def __call__(self, url, params=None, retries=2):
        self.calls.append((url, params or {}))
        return self.responder(url, params or {})


def dc_responder(url, params):
    if url.endswith("FeatureServer"):
        return {"layers": [{"id": 17, "name": "Building Permits - 2025"}, {"id": 18, "name": "Building Permits - 2026"},
                           {"id": 4, "name": "Building Permits - Last 30 Days"}]}
    if params.get("returnCountOnly"):
        return {"count": 7}
    return fixtures.DC_FEATURES


class MaskTests(unittest.TestCase):
    def test_person_and_company(self):
        self.assertEqual(mask_name("ROSA TESTOVA"), "R*** T***")
        self.assertEqual(mask_name("PEARL & ASH BUILDERS LLC"), "P*** & A*** B*** LLC")
        self.assertEqual(mask_name("FAKEMAN, MARCUS"), "F***, M***")
        self.assertEqual(mask_name("A B; A B; C D"), "A*** B***; C*** D***")
        self.assertIsNone(mask_name(None))

    def test_text_scrub(self):
        out = scrub_text("Call 202-555-0142 or foo@example.com now")
        self.assertNotIn("555", out)
        self.assertNotIn("@", out)
        self.assertEqual(len(scrub_text("x" * 1000)), 300)


class QueryTests(unittest.TestCase):
    def test_address(self):
        self.assertEqual(parse_address("1600 Pennsylvania Avenue NW"), ("1600", "PENNSYLVANIA"))
        self.assertEqual(parse_address("10 Sample Ave"), ("10", "SAMPLE"))
        self.assertEqual(parse_address("North Avenue"), (None, "NORTH AVENUE"))

    def test_quote_is_doubled_or_dropped(self):
        _, core = parse_address("5 O'Brien St")
        self.assertNotIn("'", core.replace("''", ""))


class SchemaTests(unittest.TestCase):
    def test_dates(self):
        self.assertEqual(parse_date("2025-03-24T00:00:00.000"), datetime.date(2025, 3, 24))
        self.assertEqual(parse_date(1760356800000), datetime.date(2025, 10, 13))
        self.assertIsNone(parse_date(""))

    def test_status(self):
        self.assertEqual(normalize_status("Permit Issued"), "issued")
        self.assertEqual(normalize_status("Signed-off"), "completed")
        self.assertEqual(normalize_status("NEIGHBOR NOTIFICIATION -"), "in_review")
        self.assertEqual(normalize_status("weird"), "other")


class StatsTests(unittest.TestCase):
    def test_summary(self):
        s = stats.summarize([0, 10, 20, 30, 100])
        self.assertEqual(s["n"], 5)
        self.assertEqual(s["median_days"], 20.0)
        self.assertEqual(s["max_days"], 100)
        self.assertEqual(s["share_same_day"], 0.2)

    def test_empty_and_negative(self):
        self.assertEqual(stats.summarize([]), {"n": 0})
        self.assertEqual(stats.summarize([-3, None]), {"n": 0})

    def test_by_type_min_group(self):
        rows = [{"type": "A", "days": d} for d in range(6)] + [{"type": "B", "days": 1}]
        out = stats.by_type(rows, min_n=5)
        self.assertEqual([g["type"] for g in out], ["A"])


class CityTests(unittest.TestCase):
    def test_dc_search_masks_and_filters(self):
        rec = Recorder(dc_responder)
        dc._layers_cache.clear()
        with mock.patch.object(http, "get_json", rec):
            res = tools.search_permits("dc", address="100 Example Ave NW", date_from="2025-01-01", date_to="2025-12-31")
        p = res["permits"][0]
        self.assertEqual(p["applicant_masked"], "R*** T***; P*** & A*** B*** LLC")
        self.assertEqual(p["owner_masked"], "T***, R***")
        self.assertEqual(p["status"], "issued")
        self.assertEqual(p["zip_code"], "20001")
        self.assertNotIn("555", p["description"])
        self.assertNotIn("description", res["permits"][1])  # boilerplate dropped
        where = [c[1]["where"] for c in rec.calls if "where" in c[1]][0]
        self.assertIn("LIKE '100 %EXAMPLE% NW,%'", where)
        self.assertIn("ISSUE_DATE >=", where)
        for blob in str(res).split():
            self.assertNotIn("TESTOVA", blob.upper().replace("T***", ""))

    def test_dc_times_not_available(self):
        out = tools.approval_times("DC")
        self.assertFalse(out["available"])

    def test_dc_counts_one_query_per_month(self):
        rec = Recorder(dc_responder)
        dc._layers_cache.clear()
        with mock.patch.object(http, "get_json", rec):
            out = tools.permit_counts("dc", "month", date_from="2025-01-01", date_to="2025-03-31")
        self.assertEqual([p["period"] for p in out["series"]], ["2025-01", "2025-02", "2025-03"])
        self.assertEqual(out["total"], 21)

    def test_nyc_renewal_has_no_wait(self):
        rec = Recorder(lambda u, p: fixtures.NYC_ROWS)
        with mock.patch.object(http, "get_json", rec):
            res = tools.search_permits("nyc", address="10 Sample Ave", area="brooklyn")
        a, b = res["permits"]
        self.assertEqual(a["days_to_issue"], 21)
        self.assertNotIn("days_to_issue", b)
        self.assertEqual(a["owner_masked"], "D*** M***")
        self.assertEqual(b["status"], "completed")
        params = rec.calls[0][1]
        self.assertIn("house_no = '10'", params["$where"])
        self.assertIn("borough = 'Brooklyn'", params["$where"])

    def test_nyc_numbered_streets(self):
        from permits_connector.sources.nyc import _nyc_street
        self.assertEqual(_nyc_street("5TH", "350 5th Avenue"), "FIFTH")
        self.assertEqual(_nyc_street("42ND", "120 W 42nd St"), "42")

    def test_nyc_bad_borough(self):
        with self.assertRaises(ValueError):
            tools.search_permits("nyc", area="Gotham")

    def test_chicago_times(self):
        rows = [{"permit_type": "PERMIT - NEW CONSTRUCTION", "processing_time": str(d), "issue_date": "2025-05-01T00:00:00.000"}
                for d in (10, 20, 30, 40, 50, 60)]
        rec = Recorder(lambda u, p: rows)
        with mock.patch.object(http, "get_json", rec):
            out = tools.approval_times("chicago", permit_type="new construction")
        self.assertEqual(out["overall"]["n"], 6)
        self.assertEqual(out["overall"]["median_days"], 35.0)
        self.assertTrue(any("Fewer than 30" in c for c in out["caveats"]))
        self.assertTrue(any("Only permits that were issued" in c for c in out["caveats"]))
        self.assertIn("like '%NEW CONSTRUCTION%'", rec.calls[0][1]["$where"])

    def test_chicago_search_roles(self):
        rec = Recorder(lambda u, p: fixtures.CHI_ROWS)
        with mock.patch.object(http, "get_json", rec):
            res = tools.search_permits("chicago", address="500 N Sample St")
        p = res["permits"][0]
        self.assertEqual(p["days_to_issue"], 60)
        self.assertEqual(p["owner_masked"], "H*** T***")
        self.assertEqual(p["applicant_masked"], "G*** F*** B*** INC")
        self.assertEqual(p["area"], "Ward 42")

    def test_chicago_zip_refused(self):
        with self.assertRaises(ValueError):
            tools.search_permits("chicago", zip_code="60601")

    def test_status_tries_every_city_and_survives_one_failure(self):
        def responder(url, params):
            if "cityofnewyork" in url:
                raise http.SourceError("down")
            if "cityofchicago" in url:
                return [fixtures.CHI_ROWS[0]]
            if url.endswith("FeatureServer"):
                return {"layers": [{"id": 17, "name": "Building Permits - 2025"}]}
            return {"features": []}
        dc._layers_cache.clear()
        with mock.patch.object(http, "get_json", Recorder(responder)):
            out = tools.permit_status("900000001")
        self.assertEqual(len(out["matches"]), 1)
        self.assertIn("nyc", out["errors"])

    def test_inputs_checked(self):
        with self.assertRaises(ValueError):
            tools.search_permits("dc")
        with self.assertRaises(ValueError):
            tools.search_permits("paris", address="1 Rue")
        with self.assertRaises(ValueError):
            tools.permit_counts("nyc", "week")
        with self.assertRaises(ValueError):
            tools.search_permits("dc", address="1 A St", date_from="last week")
        self.assertEqual(resolve_city("Washington DC"), "dc")


if __name__ == "__main__":
    unittest.main()
