# Throughput was flat at two concurrent requests. Was four worth testing?

2026-12-31 · Qwen4-35B-A3B · Streaming Chat Completions · [简体中文](qwen4-sweep.zh-CN.md) · [Benchmark guide](benchmark.md) · [Home](../README.md)

The first two measurements looked almost identical. One request at a time gave us 187.84 output tokens per second. Two gave us 187.34. Stopping there would have missed **322.98 tok/s at four**. We ran the sweep again in reverse order and saw the same pattern.

**Four was worth testing. Whether to use it depends on how long users can wait.** At four, P95 time to first content was under 500 ms in both sweeps but over 300 ms in both. The same measurements lead to different choices under those two budgets.

## Results from 120 requests

We tested 1 → 2 → 4 in the ascending sweep and 4 → 2 → 1 in the descending sweep. The table groups results by concurrency. Throughput is the aggregate output rate across all requests at that level.

| Concurrency | Order | OK | Output tokens | Seconds | Output tok/s | First content P95 ms | End-to-end P95 ms |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Ascending | 20/20 | 2,840 | 15.119 | 187.84 | 179.63 | 763.40 |
| 1 | Descending | 20/20 | 2,840 | 15.153 | 187.42 | 177.16 | 766.78 |
| 2 | Ascending | 20/20 | 2,340 | 12.490 | 187.34 | 216.61 | 1,285.20 |
| 2 | Descending | 20/20 | 2,340 | 12.360 | 189.32 | 189.39 | 1,260.62 |
| 4 | Ascending | 20/20 | 2,336 | 7.233 | 322.98 | 369.64 | 2,087.85 |
| 4 | Descending | 20/20 | 2,304 | 6.548 | 351.85 | 394.66 | 1,515.53 |

### Choosing what to retest

- **500 ms first-content P95 budget.** Both sweeps point to four. Check the time to finish the response as well. In the ascending sweep, end-to-end P95 reached 2.09 seconds at four, up from 0.76 seconds at one.
- **300 ms budget.** Only one and two qualified in both sweeps. Their throughput was similar, and one had lower first-content P95.

Comparing levels within each sweep in order of increasing concurrency, throughput changed by −0.3% and +1.0% from one to two, then by +72.4% and +85.9% from two to four. [InferenceLab](../inferencelab/metrics.py) marks the first gain below 10% and the first subsequent gain of at least 10%. A single flat step gives too little evidence to conclude that the hardware is saturated.

### Why the report skips the percentage change between sweeps at four

Even with the same prompt and temperature, the two runs at four produced 2,336 and 2,304 tokens with different distributions of response lengths. The tool displays both measurements and leaves the percentage change blank. Response lengths also varied across concurrency levels, so the table cannot isolate the effect of hardware or scheduling.

## Conditions and limits

- **Environment.** The client ran on the same host as a four-accelerator service using tensor parallelism (TP4). It opened a fresh connection for each request and bypassed the external gateway. Other workloads could have affected the shared service.
- **Workload.** We repeated [one English list prompt](../inferencelab/stream.py) with 64 input tokens as counted by the service, temperature zero and a 256-token output limit. The repeated prompt may have benefited from caching. We did not evaluate answer quality.
- **Metrics.** Time to first content includes connection setup and ends at the first non-blank visible text fragment. End-to-end latency runs until the stream ends. Throughput divides total successful output tokens by the elapsed time from first start to last finish at each level. P95 is the 19th sorted value out of 20.
- **Sampling.** We excluded a separate probe. A safety check stopped the initial ascending window at two after two requests completed. We discarded that entire window and reran all 20 requests at that level. All 120 requests in the six retained windows finished normally without hitting the output limit. We did not test higher concurrency or establish production capacity.

## Repeat the workload

Run these commands from the repository root with Python 3.10+. Substitute the URL and model ID of an authorized test server that supports streaming Chat Completions with usage. Each command sends 60 requests. The second starts at the highest concurrency, so check load and cost limits first.

```sh
python -m inferencelab benchmark --url http://127.0.0.1:8000/v1 --model YOUR_MODEL --concurrency 1,2,4 --requests 20 --max-tokens 256 --warmup 0 --timeout 12 --lang en --out ascending
python -m inferencelab benchmark --url http://127.0.0.1:8000/v1 --model YOUR_MODEL --concurrency 1,2,4 --requests 20 --max-tokens 256 --warmup 0 --timeout 12 --reverse --baseline ascending/summary.json --lang en --out descending
```

Open `descending/report.html`. Check success counts and observed concurrency first, then inspect first-content P95, throughput and baseline changes. To repeat with a 300 ms budget, add `--p95-ms 300` to both commands, choose fresh output directories and update the `--baseline` path accordingly.

We collected the measurements with the 0.1.0 request client and statistics functions, adding traffic checks and pauses between levels. We regenerated the reports from recorded timings and counts using 0.1.1. These 0.1.1 commands reproduce the workload and order without the site-specific safeguards. Use your own measurements to assess latency and capacity.
