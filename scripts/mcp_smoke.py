"""Starts the server the way Claude would and calls it over MCP. Needs internet."""
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    params = StdioServerParameters(command=sys.executable, args=["-B", "-m", "permits_connector.server"])
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            tools = await s.list_tools()
            print("tools:", [t.name for t in tools.tools])
            res = await s.call_tool("permit_counts", {"city": "chicago", "granularity": "year", "date_from": "2024-01-01"})
            print(res.content[0].text[:400])


asyncio.run(main())
