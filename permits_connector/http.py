"""Small HTTP helper. Tests replace `get_json` with a fake."""

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

USER_AGENT = "permits-connector/0.1 (open data reader)"
TIMEOUT = 40


class SourceError(RuntimeError):
    """A city's open data service failed or returned something unexpected."""


def get_json(url: str, params: dict = None, retries: int = 2):
    if params:
        url = url + ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    token = os.environ.get("SOCRATA_APP_TOKEN")
    if token and "data.cityof" in url:
        headers["X-App-Token"] = token
    last = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            if isinstance(data, dict) and "error" in data and "features" not in data:
                raise SourceError(f"{url.split('?')[0]} said: {data['error']}")
            return data
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            last = exc
            time.sleep(1 + attempt)
    raise SourceError(f"Could not reach {url.split('?')[0]}: {last}")
