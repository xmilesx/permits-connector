# permits-connector

This lets Claude look up building permits in Washington DC, New York City and Chicago, straight from each city's open data, and answer how long approvals take. All three cities come back in one shape, so you can compare them without translating column names.

It is built for any business that runs on paperwork, deadlines and numbers: contractors, architects, expediters, lenders, insurers, anyone who needs to know what was permitted next door or how slow a city is running this year.

## What you get

Ask Claude "what did Chicago permit at 500 N Sample St" and it calls the tool and gets back a list of permits like the one below. This record is made up and cut down to the main fields. A real one also carries the city's own status wording, fees paid, map coordinates and the name of the source.

```json
{
  "city": "chicago",
  "permit_id": "900000001",
  "permit_type": "PERMIT - NEW CONSTRUCTION",
  "status": "issued",
  "address": "500 N SAMPLE ST",
  "area": "Ward 42",
  "application_date": "2025-01-02",
  "issue_date": "2025-03-03",
  "days_to_issue": 60,
  "days_basis": "application start to issue",
  "description": "NEW 3 STORY BUILDING",
  "estimated_cost": 800000.0,
  "applicant_masked": "G*** F*** B*** INC",
  "owner_masked": "H*** T***"
}
```

Ask "how long do new construction permits take in Chicago" and you get a median, the middle range and the slow end:

```json
{
  "overall": {"n": 1550, "median_days": 56.0, "p25_days": 11.0, "p75_days": 118.8, "p90_days": 216.1}
}
```

Those numbers are from a real run on 27 November 2026: Chicago permits with "new construction" in the type, issued in the prior 12 months. Half of the 1,550 permits were issued within 56 days, and one in ten took more than 216. The full answer also has the average, the fastest and slowest, a breakdown by permit type and the caveats. To run it yourself: `python -m permits_connector times chicago --permit-type "new construction" --months-back 12`. Made-up samples of the full layout are in `examples/sample_output.json`.

Owner, applicant and contractor names are masked on purpose. Each word keeps its first letter and the rest becomes stars. Phone numbers and email addresses inside the work description are removed. A name someone typed into the work description itself is not caught. Property addresses are shown as the city published them.

## The four tools

- `search_permits`: find permits by address, ZIP (DC and NYC only), ward or borough, permit type and issue dates. Newest first, up to 100.
- `permit_status`: look up one permit by its number. Leave the city out and it tries all three.
- `approval_times`: median, 25th to 75th percentile range, 90th percentile, and a breakdown by permit type.
- `permit_counts`: permits issued per month or per year, for a type or an area.

## Install and run

```
pip install -e . && python -m permits_connector search chicago --permit-type "new construction" --limit 3
```

That prints three real permits. It needs Python 3.10 or newer and an internet connection. No account or key is needed. If your machine calls Python `python3`, use that in place of `python` here and below. If you hit a city's rate limit, set a free Socrata app token in `SOCRATA_APP_TOKEN`.

To use it from Claude Desktop, add this to the `mcpServers` section of `claude_desktop_config.json`, then restart Claude:

```json
"permits": { "command": "python", "args": ["-m", "permits_connector.server"] }
```

The same commands work from a terminal: `search`, `status`, `times` and `counts`. Run `python -m permits_connector --help`.

## Where the numbers come from

- DC: Building Permits on Open Data DC (opendata.dc.gov), published by the DC Department of Buildings, one map layer per year. The feed address still carries the agency's old name, DCRA. Open Data DC lists it under the Creative Commons Attribution 4.0 license.
- New York City: DOB NOW: Build Approved Permits on NYC Open Data (data.cityofnewyork.us), dataset rbx6-tga4, published by the NYC Department of Buildings. The dataset lists no license of its own, so the NYC Open Data terms of use apply.
- Chicago: Building Permits on the Chicago Data Portal (data.cityofchicago.org), dataset ydr8-5enu, published by the City of Chicago. Its license field reads "See Terms of Use", meaning the portal's terms.

I checked those license fields on 27 November 2026. This project is not connected to or endorsed by any of the three cities, and it does not store or republish their data. Every lookup goes to the city's own service at the time you ask.

## How well it works

What I ran on 27 November 2026 against the live services:

- 20 unit tests pass offline (`python -m unittest`). They use made-up records in each city's real column layout.
- `python scripts/live_test.py` runs all four tools on all three cities. All 12 checks passed after I fixed one bug in my own check (it flagged a company ending "LP" as an unmasked name).
- The server starts over MCP and answers a call (`python scripts/mcp_smoke.py`).

Where it missed or gave a weaker answer:

- DC cannot report approval times. The DC feed has an issue date and nothing earlier. The tool says so instead of guessing.
- Chicago counts its days from the date the city began reviewing the application, not the day the applicant first sent it in. Chicago also leaves out permits that were voided or revoked after they were issued.
- NYC has no filing date in this dataset. Its days run from plan approval to permit issue, so they leave out the review before approval. Renewals are left out of the stats, because a renewal issued two years after approval is not a wait.
- Chicago has no ZIP column, so a ZIP search there is refused with a message.
- Only issued permits are in the open data. Applications still in review, or turned down, are missing, so real waits are longer than the numbers show.
- Approval times read at most the newest 5,000 matching permits. For busy filters (NYC and Chicago over a year) the answer says it hit that cap.
- Address matching is loose. It matches the house number and the main street word and ignores street suffixes and directions, so in NYC and Chicago "120 W 42nd St" can also return "120 East 42nd Street". DC does check the quadrant when you give one (NE, NW, SE, SW). Check the address field in what comes back.
- My first try at "350 5th Avenue" in New York returned nothing because NYC spells it "Fifth Avenue". That is fixed for numbered avenues up to tenth. Other spellings may still miss.
- DC permit-number lookup with no city checks every year layer, newest first, so it is slower than the other two.

## Limits

This is a reader of public records. It does not give legal or code advice and does not tell you whether a permit is needed. A city can change a column name or dataset without notice, and then a tool will fail until the source file is updated. The data is whatever the city published, errors included.

## Layout

- `permits_connector/sources/`: one file per city, each turning its own columns into the shared record.
- `permits_connector/tools.py`: the four tools as plain functions.
- `permits_connector/server.py`: the MCP wrapper.
- `tests/`: offline tests. `scripts/`: the live test and the MCP check.

MIT license.
