"""Plain statistics for approval times. No outside libraries."""

import math
from collections import defaultdict


def percentile(sorted_values, p):
    if not sorted_values:
        return None
    if len(sorted_values) == 1:
        return float(sorted_values[0])
    k = (len(sorted_values) - 1) * p / 100
    lo, hi = math.floor(k), math.ceil(k)
    if lo == hi:
        return float(sorted_values[lo])
    return sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (k - lo)


def summarize(days):
    vals = sorted(d for d in days if d is not None and d >= 0)
    if not vals:
        return {"n": 0}
    return {
        "n": len(vals),
        "median_days": round(percentile(vals, 50), 1),
        "p25_days": round(percentile(vals, 25), 1),
        "p75_days": round(percentile(vals, 75), 1),
        "p90_days": round(percentile(vals, 90), 1),
        "mean_days": round(sum(vals) / len(vals), 1),
        "min_days": vals[0],
        "max_days": vals[-1],
        "share_same_day": round(sum(1 for v in vals if v == 0) / len(vals), 3),
    }


def by_type(rows, min_n=5, top=10):
    groups = defaultdict(list)
    for r in rows:
        groups[r["type"]].append(r["days"])
    ranked = sorted(groups.items(), key=lambda kv: -len(kv[1]))
    out = []
    for name, vals in ranked:
        if len(vals) < min_n:
            continue
        s = summarize(vals)
        s["type"] = name
        out.append(s)
        if len(out) >= top:
            break
    return out
