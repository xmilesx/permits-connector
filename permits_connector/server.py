"""MCP server. Run with: python -m permits_connector.server"""

from typing import Optional

from mcp.server.fastmcp import FastMCP

from . import tools

mcp = FastMCP("permits-connector")


@mcp.tool()
def search_permits(city: str, address: Optional[str] = None, zip_code: Optional[str] = None, area: Optional[str] = None,
                   permit_type: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None,
                   limit: int = 20) -> dict:
    """Find building permits by address or area, newest first. city is one of dc, nyc, chicago. area is a ward number 1-8 for DC, a borough name for NYC, a ward number for Chicago. permit_type matches any part of
    the city's type or work type text (for example 'plumbing' or 'new construction'). Dates are issue dates, YYYY-MM-DD.
    Owner and applicant names come back masked."""
    return tools.search_permits(city, address, zip_code, area, permit_type, date_from, date_to, limit)


@mcp.tool()
def permit_status(permit_id: str, city: Optional[str] = None) -> dict:
    """Look up one permit by its number and report its status. Leave city out to try all three cities. Only issued
    permits appear in the open data."""
    return tools.permit_status(permit_id, city)


@mcp.tool()
def approval_times(city: str, permit_type: Optional[str] = None, address: Optional[str] = None, zip_code: Optional[str] = None,
                   area: Optional[str] = None, months_back: int = 24, date_from: Optional[str] = None,
                   date_to: Optional[str] = None) -> dict:
    """How many days permits took to be approved or issued: median, middle range, 90th percentile, by permit type. What
    the days are measured between differs by city and is stated in the answer. DC reports that it cannot, because its data
    has no start date."""
    return tools.approval_times(city, permit_type, address, zip_code, area, months_back, date_from, date_to)


@mcp.tool()
def permit_counts(city: str, granularity: str = "month", permit_type: Optional[str] = None, address: Optional[str] = None,
                  zip_code: Optional[str] = None, area: Optional[str] = None, date_from: Optional[str] = None,
                  date_to: Optional[str] = None) -> dict:
    """Count permits issued per month or per year, optionally for one permit type or area."""
    return tools.permit_counts(city, granularity, permit_type, address, zip_code, area, date_from, date_to)


def main():
    mcp.run()


if __name__ == "__main__":
    main()
