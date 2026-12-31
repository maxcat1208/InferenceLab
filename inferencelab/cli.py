"""Run an offline sample or measure an explicitly selected streaming endpoint."""
import argparse
import csv
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys

from .metrics import compare, demo, diagnose, summarize, validate_baseline
from .stream import endpoint, measure, requester


def levels(value):
    values = list(map(int, value.split(",")))
    if len(set(values)) != len(values) or len(values) > 16 or min(values) < 1 or max(values) > 128:
        raise argparse.ArgumentTypeError("Use up to 16 distinct levels from 1 through 128.")
    return sorted(values)


def parser():
    app = argparse.ArgumentParser(prog="inferencelab")
    sub = app.add_subparsers(required=True, dest="action")
    cmd = sub.add_parser("benchmark", help="Measure streaming chat completions or run an offline demo.")
    mode = cmd.add_mutually_exclusive_group(required=True)
    mode.add_argument("--demo", choices=["a", "b"], help="Offline fixtures. No API calls.")
    mode.add_argument("--url", help="Base URL ending in /v1 or full chat completions URL.")
    cmd.add_argument("--model", help="Served model ID (required with --url).")
    cmd.add_argument("--api-key-env", metavar="NAME", help="Read a bearer key from this environment variable.")
    cmd.add_argument("--concurrency", type=levels, help="Ascending sweep, e.g. 1,4,8. Default 1 for live.")
    cmd.add_argument("--reverse", action="store_true", help="Measure highest concurrency first.")
    cmd.add_argument("--requests", type=int, help="Requests at each level. Live default max(20, highest level).")
    cmd.add_argument("--warmup", type=int, help="Unmeasured calls before the live sweep (default 1).")
    cmd.add_argument("--max-tokens", type=int, help="Output budget (default 128).")
    cmd.add_argument("--timeout", type=float, default=60, help="Socket and stream timeout in seconds.")
    cmd.add_argument("--p95-ms", type=float, default=500, help="First visible content P95 budget, ms.")
    cmd.add_argument("--baseline", type=Path, help="Compare a previous summary.json with the same workload.")
    cmd.add_argument("--out", type=Path, help="New output directory. Defaults to a timestamped folder.")
    cmd.add_argument("--lang", choices=["zh", "en"], default="zh", help="Initial report language.")
    return app


def export(folder, report, groups, lang):
    data = json.dumps(report, ensure_ascii=True, allow_nan=False, indent=2)
    template = Path(__file__).with_name("report.html").read_text("utf-8")
    page = template.replace("__LANG__", lang).replace("__RESULTS__", data.replace("<", "\\u003c"))
    (folder / "report.html").write_text(page, encoding="utf8")
    (folder / "summary.json").write_text(data + "\n", encoding="utf8")
    with (folder / "requests.csv").open("w", encoding="utf8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow("concurrency,start_ms,ttft_ms,latency_ms,input_tokens,output_tokens".split(","))
        for c, rows in groups.items():
            origin = min(r.start for r in rows)
            for r in sorted(rows, key=lambda r: r.start):
                if not r.error:
                    writer.writerow([c, f"{(r.start-origin)/1000:.3f}", f"{r.first/1000:.3f}",
                                     f"{(r.end-r.start)/1000:.3f}", r.inputs, r.outputs])


def execute(app, args):
    if not (0 < args.p95_ms <= 3_600_000 and 0 < args.timeout <= 3600):
        app.error("Choose a positive budget and timeout up to one hour.")
    live = not args.demo
    if not live and any(x is not None for x in (args.requests, args.max_tokens, args.model,
                                                args.warmup, args.api_key_env)):
        app.error("The demo uses fixed request counts, token lengths and no credentials.")
    sweep = args.concurrency or ([1] if live else [1, 2, 4, 8, 16, 32, 64])
    if not live and any(c not in (1, 2, 4, 8, 16, 32, 64) for c in sweep):
        app.error("Demo levels are 1,2,4,8,16,32,64.")
    count = (max(20, max(sweep)) if live else 128) if args.requests is None else args.requests
    limit = args.max_tokens if args.max_tokens is not None else 128
    warmup = args.warmup if args.warmup is not None else int(live)
    if not (max(sweep) <= count and count * len(sweep) <= 20000
            and 1 <= limit <= 65536 and 0 <= warmup <= 100):
        app.error("Require requests >= peak level, <= 20,000 total, 1–65,536 tokens and 0–100 warmups.")
    now = datetime.now(timezone.utc)
    report = dict(schema=1, generated=now.strftime("%Y-%m-%d %H:%M UTC"), synthetic=not live,
                  order="descending" if args.reverse else "ascending",
                  demo=args.demo, budget=args.p95_ms, levels=[],
                  workload=dict(profile="desk-v1" if live else "fixture-v1", requests=count,
                                warmup=warmup, max_tokens=limit if live else 65,
                                timeout=args.timeout if live else None))
    baseline = None
    if args.baseline:
        try:
            if args.baseline.stat().st_size > 1_048_576:
                raise ValueError
            baseline = json.loads(args.baseline.read_bytes())
            # Validate shape and configuration before making any paid calls.
            validate_baseline(report, baseline, sweep)
        except (OSError, TypeError, ValueError, KeyError, AttributeError, RecursionError, OverflowError):
            app.error("Invalid or incompatible baseline. Check profile, budget in tokens and request count.")
    if live:
        try:
            endpoint(args.url)
        except ValueError:
            app.error("Use a valid HTTP(S) URL without embedded credentials, query or fragment.")
        if not args.model or not args.model.strip():
            app.error("Specify --model for a live benchmark.")
        key = os.getenv(args.api_key_env) if args.api_key_env else None
        if args.api_key_env is not None and (not key or not key.isascii() or not key.isprintable()):
            app.error("The selected API key environment variable is empty or invalid.")
        request = requester(args.url, args.model, key, limit, args.timeout)
    folder = args.out or Path(now.strftime("inferencelab-%Y%m%d-%H%M%S-%f"))
    if folder.exists():
        app.error("Output directory already exists. Choose a new --out directory.")
    print(f"{'LIVE' if live else 'SYNTHETIC'} | {count} × {len(sweep)} requests + {warmup} warmup",
          flush=True)
    if live:
        for _ in range(warmup):
            warm = request()
            if warm.error:
                app.error(f"Warmup failed ({warm.error}). Sweep cancelled. Use --warmup 0 for diagnostic runs.")
    groups = {}
    print("target  peak    OK / all    tok/s   P95 ms   errors")
    for c in (reversed(sweep) if args.reverse else sweep):
        rows = measure(request, c, count) if live else demo(c, args.demo)
        groups[c] = rows
        s = summarize(c, rows)
        report["levels"].append(s)
        print(f"{c:6} {s['peak']:5} {s['ok']:5} / {count:<4} {s['tps']:7.2f} "
              f"{str(s['p95']) if s['p95'] is not None else '-':>8}   {s['errors'] or '-'}", flush=True)
    report["levels"].sort(key=lambda row: row["c"])
    report.update(diagnose(report["levels"], args.p95_ms))
    if baseline is not None:
        compare(report, baseline)
    print("Suggested levels:", report["band"] or "none", "| First gain below 10%:", report["knee"] or "none")
    if report["rebound"]:
        print("Gain returned to at least 10% at level", report["rebound"])
    if any(s.get("change", {}).get("regression") for s in report["levels"]):
        print("Review: potential regression vs baseline.")
    folder.mkdir(parents=True, exist_ok=False)
    export(folder, report, groups, args.lang)
    print(folder / "report.html")
    return int(any(s["errors"] for s in report["levels"]))


def main(argv=None):
    app = parser()
    args = app.parse_args(argv)
    try:
        return execute(app, args)
    except OSError:
        app.error("Cannot access output directory or report template. Check permissions and free space.")
