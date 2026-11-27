"""Fold each city's status words into a short shared list."""

_MAP = {
    # DC
    "PERMIT ISSUED": "issued", "COMPLETED": "completed", "PERMIT CANCELED": "cancelled",
    "PERMIT CANCELLED": "cancelled", "APPLICATION CANCELED": "cancelled",
    "APPLICATION WITHDRAWN": "cancelled", "PERMIT REVOKED": "cancelled", "EXPIRED": "expired",
    "APPLICATION APPROVED": "approved", "READY FOR ISSUANCE": "approved",
    "PROJECTDOX UNDER REVIEW": "in_review", "APPLICATION SCREENING": "in_review",
    "PAYMENT PENDING": "in_review", "PAYMENT DUE": "in_review",
    "CONTRACTOR INFORMATION MI": "in_review", "PROJECTDOX ACCEPTED": "in_review",
    # NYC
    "SIGNED-OFF": "completed",
    # Chicago
    "ACTIVE": "issued", "COMPLETE": "completed", "CANCELLED": "cancelled",
    "REVOKED": "cancelled", "SUSPENDED": "suspended", "PHASED PERMITTING": "issued",
}


def normalize_status(raw):
    if not raw:
        return "other"
    key = str(raw).strip().upper()
    if key in _MAP:
        return _MAP[key]
    if key.startswith("NEIGHBOR NOTIF"):
        return "in_review"
    return "other"
