"""Shared bits for Socrata datasets (NYC and Chicago)."""

from .. import http


def fetch(domain: str, dataset: str, params: dict):
    return http.get_json(f"https://{domain}/resource/{dataset}.json", params)


def esc(value: str) -> str:
    return value.replace("'", "''")
