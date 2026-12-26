[![InferenceLab · Launch the interactive lab](assets/cover.svg)](https://maxcat1208.github.io/InferenceLab/#routing/en)

<p align="center">
  <strong><a href="https://maxcat1208.github.io/InferenceLab/#routing/en">Open lab&nbsp;↗</a></strong> &nbsp;·&nbsp;
  <a href="https://maxcat1208.github.io/InferenceLab/">中文实验室</a> &nbsp;·&nbsp;
  <a href="README.zh-CN.md">中文说明</a> &nbsp;·&nbsp;
  <a href="https://github.com/maxcat1208/InferenceLab/tree/showcase/inference-experiments">Source</a> &nbsp;·&nbsp;
  <a href="https://github.com/maxcat1208/InferenceLab/blob/showcase/inference-experiments/lab.html">Offline</a> &nbsp;·&nbsp;
  <a href="LICENSE">License</a>
</p>

## Pick an experiment

**How long would you wait for a cache hit?** Node A can reuse 90% of your prompt after a 120 ms wait. Node B has an empty cache and can start now. When would you switch to A?

**InferenceLab** runs in your browser without a GPU or installation. The examples use synthetic data and cannot predict hardware performance.

<table>
<tr>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#routing/en"><img src="assets/routing.svg" width="100%" alt="A takes 130 ms, B takes 80 ms."><br>
<b>01 · Cache routing</b></a><br>
Set A’s queue to 70 ms for a tie. At 20 ms, how much does A save?
</td>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#speculative/en"><img src="assets/speculative.svg" width="100%" alt="At K = 4 the speedup drops from 1.861× to 0.773×."><br>
<b>02 · Speculative decoding</b></a><br>
Try both 90% acceptance presets at K = 4. Which batch size drops below 1×?
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#benchmark/en"><img src="assets/benchmark.svg" width="100%" alt="Throughput rises 18.8%. P95 time to first token rises from 108 to 203 ms."><br>
<b>03 · Benchmark analyzer</b></a><br>
At concurrency 4, throughput rises 18.8%. Which run has a higher P95 time to first token?
</td>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#scheduler/en"><img src="assets/scheduler.svg" width="100%" alt="In 16 turns, queue counts change from 8, 0, 0, 8 to 4, 4, 4, 4."><br>
<b>04 · Qwen4 dual drafts</b></a><br>
Switch from 16 turns to <b>First four</b>. How many queues does each policy serve?
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#prefix/en"><img src="assets/prefix.svg" width="100%" alt="ABCD, ABCX and XBCD reuse four, three and zero pages."><br>
<b>05 · Prefix cache</b></a><br>
Try ABCD, ABCX and XBCD. Why can changing one page cost four hits?
</td>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#topk/en"><img src="assets/topk.svg" width="100%" alt="Two items score 7 and compete for the last slot."><br>
<b>06 · Top-K ties</b></a><br>
Change K from 2 to 3. When do the forward and reverse scans pick different IDs?
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#paired/en"><img src="assets/paired.svg" width="100%" alt="Both runs score 4 out of 8. Four verdicts change."><br>
<b>07 · Paired scores</b></a><br>
Both runs score 4/8. Mark Q3 correct in B to bring the flip rate down from 50% to 37.5%.
</td>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#replay/en"><img src="assets/replay.svg" width="100%" alt="One request, two emissions and one simulated action."><br>
<b>08 · Tool replay</b></a><br>
Compare redelivery with double emission. Which counter tells them apart first?
</td>
</tr>
</table>

**Try your own data.** Compare two [numeric CSV files](https://github.com/maxcat1208/InferenceLab/blob/showcase/inference-experiments/experiments/benchmark-analyzer/README.md) in the benchmark analyzer. Both stay in your browser.

**Run offline.** Download `lab.html` from the [offline file page](https://github.com/maxcat1208/InferenceLab/blob/showcase/inference-experiments/lab.html) and open it locally. The [full lab and tests](https://github.com/maxcat1208/InferenceLab/tree/showcase/inference-experiments) live on `showcase/inference-experiments`. The `main` branch contains the Python study below.

## Qwen4 dual-draft scheduling

We encountered a scheduling problem while serving **Qwen4-35B-A3B** with two speculative drafters, MTP and DFlash2.

### Why do two queues get no service in the first 16 turns?

Suppose the server switches drafter each turn. It also alternates between reading a prompt (*prefill*) and generating a reply (*decode*). If both decisions follow the same clock, one drafter can always land on prefill and the other on decode.

![A 16-turn synthetic trace. Sharing phase state serves the four queues 8, 0, 0, 8 times. Separate phase state serves each queue four times.](timeline.svg)

The text reply is ready from the start but gets **zero turns out of 16**. Giving each drafter its own phase state changes the counts from `8 / 0 / 0 / 8` to `4 / 4 / 4 / 4`. Every queue gets a turn within the first four decisions.

### Reproduce the trace

Python 3.10+ · standard library · CPU only

```sh
git clone https://github.com/maxcat1208/InferenceLab.git
cd InferenceLab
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
