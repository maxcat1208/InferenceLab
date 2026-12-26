# InferenceLab

**English** · [简体中文](README.zh-CN.md) · [Usage terms](LICENSE)

**[Open the online lab](https://maxcat1208.github.io/InferenceLab/#routing/en) · [Offline HTML](lab.html)**

One node can reuse 90% of a prompt but has a 120 ms queue. Another is idle with an empty cache. Which one should serve the request? Change only the queue time and find where the decision flips.

### Eight interactive experiments

| Try online | Change one thing | Example and source |
| --- | --- | --- |
| [Cache routing](https://maxcat1208.github.io/InferenceLab/#routing/en) | Lower the wait at A from 120 ms to 70 ms and then 20 ms | [B wins by 50 ms, then a tie, then A wins by 50 ms](experiments/cache-routing/README.md) |
| [Speculative decoding](https://maxcat1208.github.io/InferenceLab/#speculative/en) | Compare the two 90% acceptance presets | [At K=4 the simulated speedup falls from 1.861× to 0.773×](experiments/speculative-decoding/README.md) |
| [Benchmark analyzer](https://maxcat1208.github.io/InferenceLab/#benchmark/en) | Examine concurrency 4 | [Throughput rises 18.8% while P95 time to first token rises from 108 to 203 ms](experiments/benchmark-analyzer/README.md) |
| [Dual drafts](https://maxcat1208.github.io/InferenceLab/#scheduler/en) | Inspect just the first four decisions | [Two queues served with shared phase, four with independent phases](compare.py) |
| [Prefix cache](https://maxcat1208.github.io/InferenceLab/#prefix/en) | Warm with `ABCD`, change the last or first page | [The three trials reuse 4, 3 and 0 pages](experiments/prefix-cache/README.md) |
| [Top-K ties](https://maxcat1208.github.io/InferenceLab/#topk/en) | Raise K from 2 to 3 | [Traversal order changes membership at K=2 and only order at K=3](experiments/topk-ties/README.md) |
| [Paired scores](https://maxcat1208.github.io/InferenceLab/#paired/en) | Flip B’s verdict on Q3 | [The flip rate falls from 50% to 37.5%](experiments/paired-eval/README.md) |
| [Tool replay](https://maxcat1208.github.io/InferenceLab/#replay/en) | Compare redelivery and double emission | [Both count one action. Delivery counts distinguish them](experiments/tool-replay/README.md) |

All presets use synthetic data. The speculative cost curve is illustrative and uses ordinary decoding at the same batch size as the baseline. No model or tool runs, and the examples cannot predict hardware performance.

### Compare your own runs

Open the analyzer and expand **CSV schema & sample files** to download a template. Each successful request contributes six numbers describing concurrency, start, first-token latency, total latency and input/output token counts. Each file supports up to 2 MiB, 30,000 rows and 16 concurrency levels. Calculations stay in the current tab. Reset clears imported results. Links carry only the selected experiment and language.

For fully offline use, download [lab.html](lab.html) from the GitHub file view and open it in a browser. Remove identifiers and prompts before importing.

### Reproduce and test

Python 3.10+ runs the simulations and checks the generated files. Add `--all` to include browser logic tests with Node.js 20+. No third-party packages are needed.

```sh
git clone --single-branch --branch showcase/inference-experiments https://github.com/maxcat1208/InferenceLab.git
cd InferenceLab
python -B check_all.py
python -B check_all.py --all
python -B experiments/cache-routing/routing.py
python -B experiments/speculative-decoding/speculative.py
python -B experiments/paired-eval/paired.py --ids
python -B experiments/topk-ties/topk.py
python -B experiments/prefix-cache/prefix_cache.py
python -B experiments/tool-replay/tool_replay.py --case transport --trace
```

After editing [the template](web/lab.template.html) or the experiment scripts and styles, run `python -B build_lab.py` and commit both the [offline page](lab.html) and [site entry point](docs/index.html). Available for noncommercial study, research and evaluation under the [usage terms](LICENSE). Commercial use requires prior written permission.

## Original study · Qwen4 dual-draft scheduling

We encountered a scheduling problem while serving **Qwen4-35B-A3B** with two speculative drafters, MTP and DFlash2.

### How can two alternating queues leave a request waiting?

Suppose the server switches drafter each turn. It also alternates between reading a prompt (*prefill*) and generating a reply (*decode*). If both decisions follow the same clock, one drafter can always land on prefill and the other on decode.

![A 16-turn synthetic trace. Sharing phase state serves the four queues 8, 0, 0, 8 times. Separate phase state serves each queue four times.](timeline.svg)

In this example, the text reply gets **zero turns out of 16** even though it is ready from the start. Let each drafter remember its own next phase and all four queues get a turn within the first four decisions.

### Reproduce the trace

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

### Compare your own workload

[Open an issue](https://github.com/maxcat1208/InferenceLab/issues) with a small synthetic request list, your Python version and the first turn where the policies differ. Please omit real prompts, credentials and service addresses.

The example and accompanying materials are available for noncommercial study, research and evaluation under the [usage terms](LICENSE). Commercial use requires prior written permission. For licensing inquiries, [contact the maintainer](https://github.com/maxcat1208/InferenceLab/issues/new?title=Commercial%20licensing%20inquiry) without posting confidential details.
