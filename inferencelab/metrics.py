"""Aggregation, reproducible synthetic data and conservative comparisons."""
from collections import Counter
import hashlib
import json
from math import ceil, isfinite

from .stream import Sample


def demo(level, side):
    """Extend the lab's A/B fixtures by two deliberately congested levels."""
    idx = level.bit_length() - 1
    base = (40, 50, 60, 80, 125, 415, 990)[idx]
    step = ((11, 12, 14, 16, 21, 36, 70) if side == "a"
            else (10, 11, 11, 13, 17, 30, 60))[idx]
    tail = 130 if side == "b" and level >= 4 else 35
    rows, start, end = [], 0, 0
    for i in range(128):
        pos = i * 37 % 128
        first = (base + pos % 27 + (tail if pos >= 116 else 0)) * 1000
        row = Sample(start, start + first + step * 64000, first, 256, 65)
        rows.append(row)
        end = max(end, row.end)
        if (i + 1) % level == 0:
            start = end
    return rows


def quantile(values, pct):
    return round(sorted(values)[ceil(len(values) * pct / 100) - 1], 3) if values else None


def summarize(level, rows):
    start, end = min(r.start for r in rows), max(r.end for r in rows)
    good = [r for r in rows if not r.error]
    first = [r.first / 1000 for r in good]
    latency = [(r.end - r.start) / 1000 for r in good]
    # Overall per-request output rate includes TTFT and any reasoning tokens in usage.
    rates = [1e6 * r.outputs / (r.end - r.start) for r in good]
    events = sorted(e for r in rows for e in [(r.start, 1), (r.end, -1)])
    active = peak = 0
    for _, change in events:
        active += change
        peak = max(active, peak)
    lengths = sorted((r.inputs, r.outputs) for r in good)
    return dict(c=level, peak=peak, count=len(rows), ok=len(good),
                errors=dict(sorted(Counter(r.error for r in rows if r.error).items())),
                limited=sum(r.limited for r in rows), p50=quantile(first, 50),
                p95=quantile(first, 95), p99=quantile(first, 99), latency=quantile(latency, 95),
                rate=quantile(rates, 50), seconds=(end - start) / 1e6,
                tps=round(sum(r.outputs for r in good) * 1e6 / max(1, end - start), 3),
                length_id=hashlib.sha256(json.dumps(lengths).encode()).hexdigest())


def diagnose(rows, target):
    def complete(r):
        return r["ok"] == r["count"] and r["peak"] == r["c"] and r["tps"] > 0

    valid = [complete(r) and r["p95"] <= target for r in rows]
    band = []
    if any(valid):
        best = max((i for i, ok in enumerate(valid) if ok), key=lambda i: rows[i]["tps"])
        lo = hi = best
        threshold = rows[best]["tps"] * .9
        while lo and valid[lo-1] and rows[lo-1]["tps"] >= threshold:
            lo -= 1
        while hi + 1 < len(rows) and valid[hi+1] and rows[hi+1]["tps"] >= threshold:
            hi += 1
        band = [r["c"] for r in rows[lo:hi+1]]
    # One low-gain step is not evidence that a server has run out of capacity.
    knee = rebound = None
    for a, b in zip(rows, rows[1:]):
        if not (complete(a) and complete(b)):
            continue
        if b["tps"] * 10 < a["tps"] * 11:
            if knee is None:
                knee = b["c"]
        elif knee is not None:
            rebound = b["c"]
            break
    return {"band": band, "knee": knee, "rebound": rebound}


def validate_baseline(current, prior, sweep):
    if (prior.get("schema") != current["schema"] or prior.get("workload") != current["workload"]
            or prior.get("synthetic") is not current["synthetic"]):
        raise ValueError
    old = {r["c"]: r for r in prior["levels"]}
    if len(old) != len(prior["levels"]) or not set(sweep).intersection(old):
        raise ValueError
    for c, a in old.items():
        if not (type(c) is int and 1 <= c <= 128 and type(a["count"]) is int
                and a["count"] == current["workload"]["requests"]
                and type(a["ok"]) is int and 0 <= a["ok"] <= a["count"]
                and type(a["peak"]) is int and 0 <= a["peak"] <= c
                and type(a["limited"]) is int and 0 <= a["limited"] <= a["count"]
                and isinstance(a["length_id"], str)):
            raise ValueError
        for key in ("tps", "p95"):
            if key == "p95" and a["ok"] == 0 and a[key] is None:
                continue
            if (type(a[key]) not in (int, float) or not isfinite(a[key])
                    or not (a[key] == 0 or .001 <= a[key] <= 1e18)):
                raise ValueError
    return old


def compare(current, prior):
    """Never interpolate a different load, hide failures or import text from a baseline."""
    old = validate_baseline(current, prior, [r["c"] for r in current["levels"]])
    for r in current["levels"]:
        a = old.get(r["c"])
        if a is None:
            continue
        delta = {"failed": a["ok"] - r["ok"], "regression": r["ok"] < a["ok"]}
        r["change"] = delta
        if (a["ok"] != a["count"] or r["ok"] != r["count"] or a["peak"] != r["c"]
                or r["peak"] != r["c"] or a["length_id"] != r["length_id"]
                or r["limited"] != a["limited"]):
            continue
        for key in ("tps", "p95"):
            if a[key]:
                diff = (r[key] / a[key] - 1) * 100
                delta[key] = round(diff, 2)
        delta["regression"] |= delta.get("tps", 0) <= -5 or delta.get("p95", 0) >= 5
