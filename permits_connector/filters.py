from dataclasses import dataclass
from datetime import date
from typing import Optional


@dataclass
class Filters:
    address: Optional[str] = None
    zip_code: Optional[str] = None
    area: Optional[str] = None        # DC ward, NYC borough, Chicago ward
    permit_type: Optional[str] = None  # matched as "contains", any case
    date_from: Optional[date] = None   # issue date, inclusive
    date_to: Optional[date] = None     # issue date, inclusive
