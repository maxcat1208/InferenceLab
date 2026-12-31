# Compare streaming inference runs

[简体中文](benchmark.zh-CN.md) · [Home](../README.md) · [Qwen4 case study](qwen4-sweep.md) · [License](../LICENSE)

Run from the checkout with Python 3.10+ and the standard library. To get the `inferencelab` executable, run `python -m pip install .` in a virtual environment. This builds the package with setuptools. This version has no PyPI release.

## Compare local fixtures

```sh
python -m inferencelab benchmark --demo a --out run-a
python -m inferencelab benchmark --demo b --baseline run-a/summary.json --lang en --out run-b
```

Open `run-b/report.html` and select 32. B gains 11.6% throughput over A at that concurrency, yet P95 time to first content rises from 463 to 558 ms. Moving from 16 to 32 in B gains only 8.2%. The table compares runs. The panel next to the plot compares neighboring levels. The first five levels reproduce the browser fixtures. Two more illustrate congestion. Each level has 128 synthetic requests.

## Test an authorized endpoint

Replace the served model ID. This example sends one warmup and 60 measured requests. Check capacity and cost first. Start small and use an isolated service.

```sh
python -m inferencelab benchmark --url http://127.0.0.1:8000/v1 --model YOUR_MODEL --concurrency 1,2,4 --requests 20 --p95-ms 500 --lang en --out before
```

Repeat after a version change with `--out after --baseline before/summary.json`. Use a new output directory each time. Omit `--out` for a timestamped directory. Reports can switch languages. For options see `python -m inferencelab benchmark --help`.

- Supply a base URL ending in `/v1` or a full `/chat/completions` URL. Each request opens a fresh direct connection. Redirects are rejected. Use HTTPS off the loopback interface. For authentication, `--api-key-env MY_SERVICE_KEY` names an existing environment variable. Keep credentials out of command arguments.
- The service must accept streaming Chat Completions, `stream_options.include_usage`, temperature zero and `max_tokens` (default 128, set with `--max-tokens`). One fixed English list prompt is repeated. Prefix caching can affect results. This profile covers only this workload.
- Live default concurrency is 1. Select up to 16 levels, each 1–128. Per-level count defaults to the larger of 20 and the highest level. Use at least the highest level and at most 20,000 measured requests total. One serial warmup precedes the sweep. It aborts on failure. Use `--warmup 0` for diagnostics. Levels run in ascending order by default. Use `--reverse` to measure the highest level first. Each level has its own fixed thread pool. A worker replaces a completed request immediately, with no retries.
- `--timeout` defaults to 60 seconds per socket operation with an elapsed-time check on each SSE line. DNS and blocking reads can delay cancellation. Success requires HTTP 200, an event stream, non-blank visible content, a stop or length finish, valid usage counts and the closing `[DONE]`. A length stop counts separately and may accompany success or failure. Output correctness is outside scope.
- Exit 0 for all measured requests successful, 1 for a report containing failures, 2 for invalid settings, warmup or output errors. Performance flags alone leave the status unchanged.

## Reading results

| File | Purpose |
| --- | --- |
| `report.html` | Self-contained bilingual report with per-level diagnostics and comparison flags. |
| `summary.json` | Aggregates, parameters and a digest of token-length pairs for baseline checks. |
| `requests.csv` | Successful requests for the [offline analyzer](../lab.html). Header only if all failed. |

Reports omit model ID, address, credentials, prompts and response text. Track service versions, hardware, cache state and conditions separately. Review the numbers before sharing.

- The client clock includes connection setup. First content excludes role-only, whitespace and separate reasoning deltas. End-to-end time runs through stream completion. Percentiles use nearest rank on successful requests. Tail estimates are noisy at low sample counts.
- Throughput divides successful completion tokens by the full level duration, including failures. Per-request rate is median output tokens divided by elapsed time per request, including the initial wait. Usage can include reasoning. The original browser analyzer computes decode speed separately and uses successful rows only. Its throughput window may differ after failures.
- Suggested levels achieve the target in-flight count, have no errors and meet the P95 budget (default 500 ms). They form a contiguous band of tested levels within 90% or better of the best eligible throughput. We mark the first gain below 10% between adjacent fully reached error-free levels, then flag any later return to at least 10% growth under the same checks. Recheck both heuristics before making capacity decisions.
- Baselines require the same workload configuration and overlapping levels. Performance deltas require fully reached, error-free levels with identical input/output length multisets and length-stop counts. Review throughput drops or P95 increases of at least 5%, or any increase in failures. Control hardware and cache conditions separately.
