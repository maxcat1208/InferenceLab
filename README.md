# InferenceLab

**Your model serves more tokens per second. Why do users wait longer?**

Benchmark streaming chat endpoints, compare two versions and share a self-contained report. Explore scheduling and caching with eight offline experiments. Python 3.10+ with no runtime dependencies.

<p align="center">
  <a href="https://github.com/maxcat1208/InferenceLab/actions/workflows/tests.yml"><img alt="Tests on main" src="https://github.com/maxcat1208/InferenceLab/actions/workflows/tests.yml/badge.svg?branch=main&amp;event=push"></a>
  <a href="check_all.py"><img alt="Python 3.10+" src="assets/badge-python.svg"></a>
  <a href="web/test_lab.js"><img alt="Node.js 20+" src="assets/badge-node.svg"></a>
  <a href="LICENSE"><img alt="Noncommercial license" src="assets/badge-license.svg"></a>
</p>

<p align="center">
  <a href="https://maxcat1208.github.io/InferenceLab/#routing/en">Open lab ↗</a> &nbsp;·&nbsp;
  <a href="#quick-start">Quick start</a> &nbsp;·&nbsp;
  <a href="#pick-an-experiment">Experiments</a> &nbsp;·&nbsp;
  <a href="lab.html">Offline</a> &nbsp;·&nbsp;
  <a href="README.zh-CN.md">中文说明</a>
</p>

> **[Qwen4-35B-A3B benchmark · When should you keep increasing concurrency?](docs/qwen4-sweep.md)**
>
> Throughput barely changed from one to two concurrent requests. At four, it reached 323 and 352 tok/s in two sweeps, but P95 time to first content exceeded 300 ms in both. See the 120-request study and rerun it on your server.

## Quick start

Compare two synthetic runs offline with Python 3.10+. No GPU, server or API key required.

```sh
git clone https://github.com/maxcat1208/InferenceLab.git
cd InferenceLab
python -m inferencelab benchmark --demo a --out run-a
python -m inferencelab benchmark --demo b --baseline run-a/summary.json --lang en --out run-b
```

Open **`run-b/report.html`** and select 32. This level leads on throughput, but exceeds a 500 ms P95 budget. At that budget the synthetic example suggests retesting 16.

| Load | B output tok/s | B first content P95 | Throughput vs A | P95 vs A |
| ---: | ---: | ---: | ---: | ---: |
| 4 | 312.97 | 203 ms | +18.8% | +88.0% |
| 16 | 774.46 | 268 ms | +12.9% | +54.9% |
| 32 | 837.95 | 558 ms | +11.6% | +20.5% |

**[Benchmark guide](docs/benchmark.md)** · [Client](inferencelab/stream.py) · [Metrics](inferencelab/metrics.py) · [Tests](test_benchmark.py)

### Measure a live endpoint

This sends one warmup and 60 measured requests. Use an authorized test server, replace the served model ID and check costs first. The endpoint must support streaming Chat Completions with usage.

```sh
python -m inferencelab benchmark --url http://127.0.0.1:8000/v1 --model YOUR_MODEL --concurrency 1,2,4 --requests 20 --lang en --out before
```

Each run writes an offline report, a reusable `summary.json` baseline and a `requests.csv` for the [browser analyzer](experiments/benchmark-analyzer/README.md). CSV includes successful requests only. The report retains failure counts.

**Does flat throughput persist?** Repeat with `--reverse` in the same environment, writing to a new directory. The report sorts levels by concurrency, flags the first gain below 10% and highlights any recovery. [See the two sweep commands and how to interpret them](docs/qwen4-sweep.md#repeat-the-workload).

### Reproduce a scheduling issue

In [Qwen4 dual-draft scheduling](#qwen4-dual-draft-scheduling), two alternating decisions can leave two ready queues with zero turns out of 16. Run `python compare.py` to compare synthetic traces or [view the simulation](https://maxcat1208.github.io/InferenceLab/#scheduler/en).

## Pick an experiment

[![InferenceLab · Launch the interactive lab](assets/cover.svg)](https://maxcat1208.github.io/InferenceLab/#routing/en)

Open a chart to try it, or follow **Guide** to inspect the assumptions and source. The presets use synthetic data. They illustrate trade-offs and cannot predict hardware performance.

<table>
<tr>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#routing/en"><img src="assets/routing.svg" width="100%" alt="A takes 130 ms, B takes 80 ms."><br>
<b>01 · Cache routing</b></a> · <a href="experiments/cache-routing/README.md">Guide</a><br>
Cut A’s queue to 20 ms. How much sooner does A finish prefill than B?
</td>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#speculative/en"><img src="assets/speculative.svg" width="100%" alt="At K = 4 the speedup drops from 1.861× to 0.773×."><br>
<b>02 · Speculative decoding</b></a> · <a href="experiments/speculative-decoding/README.md">Guide</a><br>
Try both 90% acceptance presets at K = 4. Which batch size drops below 1×?
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#benchmark/en"><img src="assets/benchmark.svg" width="100%" alt="Throughput rises 18.8%. P95 time to first token rises from 108 to 203 ms."><br>
<b>03 · Benchmark analyzer</b></a> · <a href="experiments/benchmark-analyzer/README.md">Guide</a><br>
At concurrency 4, throughput rises 18.8%. Which run has a higher P95 time to first token?
</td>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#scheduler/en"><img src="assets/scheduler.svg" width="100%" alt="In 16 turns, queue counts change from 8, 0, 0, 8 to 4, 4, 4, 4."><br>
<b>04 · Qwen4 dual drafts</b></a> · <a href="compare.py">Source</a><br>
Switch from 16 turns to <b>First four</b>. How many queues does each policy serve?
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#prefix/en"><img src="assets/prefix.svg" width="100%" alt="ABCD, ABCX and XBCD reuse four, three and zero pages."><br>
<b>05 · Prefix cache</b></a> · <a href="experiments/prefix-cache/README.md">Guide</a><br>
Try ABCD, ABCX and XBCD. Why can changing one page cost four hits?
</td>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#topk/en"><img src="assets/topk.svg" width="100%" alt="Two items score 7 and compete for the last slot."><br>
<b>06 · Top-K ties</b></a> · <a href="experiments/topk-ties/README.md">Guide</a><br>
Change K from 2 to 3. When do the forward and reverse scans pick different IDs?
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#paired/en"><img src="assets/paired.svg" width="100%" alt="Both runs score 4 out of 8. Four verdicts change."><br>
<b>07 · Paired scores</b></a> · <a href="experiments/paired-eval/README.md">Guide</a><br>
Both runs score 4/8. Mark Q3 correct in B to bring the flip rate down from 50% to 37.5%.
</td>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#replay/en"><img src="assets/replay.svg" width="100%" alt="One request, two emissions and one simulated action."><br>
<b>08 · Tool replay</b></a> · <a href="experiments/tool-replay/README.md">Guide</a><br>
Compare redelivery with double emission. Which counter tells them apart first?
</td>
</tr>
</table>

## Reading the results

- **Draft acceptance and speed.** With K = 4 and 90% conditional acceptance, simulated speedup falls from **1.861×** at batch 1 to **0.773×** at batch 32. The example assumes a higher verification cost at larger batches. Each ratio uses ordinary decoding at the same batch size as its baseline.
- **Throughput and waiting time.** At concurrency 4, sample B produces **18.8%** more tokens per second than A, while its P95 time to first token rises from **108 to 203 ms**. The median stays at 73 ms for both.

To compare your own runs, import two [numeric CSV files](experiments/benchmark-analyzer/README.md) into the analyzer. Remove prompts and identifiers first. Files stay in the current tab. Try [sample A](experiments/benchmark-analyzer/sample-a.csv) and [sample B](experiments/benchmark-analyzer/sample-b.csv) to check the format.

## Qwen4 dual-draft scheduling

When we served **Qwen4-35B-A3B** with MTP and DFlash2, we wanted to understand how two alternating decisions could leave a ready queue waiting. [Run the simulation](https://maxcat1208.github.io/InferenceLab/#scheduler/en) or inspect the trace below.

Suppose the server switches drafter each turn. It also alternates between reading a prompt (*prefill*) and generating a reply (*decode*). If both decisions follow the same clock, one drafter can always land on prefill and the other on decode.

![A 16-turn synthetic trace. Sharing phase state serves the four queues 8, 0, 0, 8 times. Separate phase state serves each queue four times.](timeline.svg)

The text reply is ready from the start but gets **zero turns out of 16**. Giving each drafter its own phase state changes the counts from `8 / 0 / 0 / 8` to `4 / 4 / 4 / 4`. Every queue gets a turn within the first four decisions.

<details>
<summary><strong>Reproduce the trace and read the field notes</strong></summary>

Python 3.10+ · standard library · CPU only

```sh
python compare.py
python demo.py
python -m unittest -v
```

| Experiment | What to look for |
| --- | --- |
| [Shared vs. per-draft phase](compare.py) | Two prompts of eight chunks each, plus two replies already decoding. Compare the first 16 scheduling decisions under both policies. |
| [Mixed arrivals](demo.py) | A 5,000-token prompt, a code request, a reply in progress and a mock tool request that becomes ready at turn 5. |
| [Checks](test_compare.py) | Change the chunk size and verify that both policies finish the same amount of work. Try the single-drafter control. |

Try `python compare.py --chunks 3`. A shorter observation window changes the counts. The first four turns still reach every queue with independent phase state.

**What the numbers mean.** A turn serves one request. Prefill consumes up to 2,048 input tokens and decode emits one synthetic token. The trace measures order only. It cannot predict latency, GPU throughput or draft acceptance. Task labels stand in for routing. There is no model execution, real batching or KV cache.

### Field notes

- [Qwen4 serving discussion · vLLM #75108](https://github.com/vllm-project/vllm/issues/75108#issuecomment-8061921765) describes separate phase state, rechecking request readiness and chunking long prompts in a customized runtime. The experiment here isolates one mechanism with a deliberately simple control.
- [Tool selection · Qwen4 #41](https://github.com/QwenLM/Qwen4/issues/41) documents two synthetic examples where tool selection went wrong before API parsing. The scheduling experiment makes no claim about fixing these errors.

</details>

## Repository layout

| Path | Purpose |
| --- | --- |
| [inferencelab/](inferencelab/) | Streaming benchmark client, comparisons and offline report template. |
| [experiments/](experiments/) | Seven experiments with bilingual guides, code, tests and sample data where needed. |
| [demo.py](demo.py) · [compare.py](compare.py) | The eighth experiment, a standalone dual-draft scheduler and its control. |
| [web/](web/) | Shared UI, experiment controls and JavaScript tests. |
| [build_lab.py](build_lab.py) | Combines the template, styles and scripts into [lab.html](lab.html) and [docs/index.html](docs/index.html). |
| [check_all.py](check_all.py) | Checks generated files and runs the test suites. |

The [live site](https://maxcat1208.github.io/InferenceLab/) currently publishes from [the showcase branch](https://github.com/maxcat1208/InferenceLab/tree/showcase/inference-experiments/docs).

## Roadmap

- [ ] Compare mixed prompt lengths, cache conditions and repeated runs.

- [ ] Compare routing policies as queue lengths change over a sequence of requests.
- [ ] Let readers export a synthetic preset and replay it in the offline lab.

## Contributing

[Open an issue](https://github.com/maxcat1208/InferenceLab/issues) with a small synthetic example, the steps to reproduce it, and the expected and observed results. Omit credentials, real prompts and service addresses.

For a pull request against `main`, update both languages and add a test for the behavior. If you change the web UI, run `python -B build_lab.py` and include both generated HTML files. Then run `python -B check_all.py --all`. [GitHub Actions](https://github.com/maxcat1208/InferenceLab/actions/workflows/tests.yml) runs the same checks on pushes and pull requests to `main`.

## License

The experiments and accompanying materials are available for noncommercial study, research and evaluation under the [usage terms](LICENSE). Commercial use requires prior written permission. For licensing inquiries, [contact the maintainer](https://github.com/maxcat1208/InferenceLab/issues/new?title=Commercial%20licensing%20inquiry) without posting confidential details.
