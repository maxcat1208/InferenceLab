# InferenceLab

**[Open the interactive lab →](https://maxcat1208.github.io/InferenceLab/#routing/en)** · **[打开中文实验室 →](https://maxcat1208.github.io/InferenceLab/)** · [简体中文说明](README.zh-CN.md) · [Usage terms](LICENSE)

Explore eight LLM inference experiments in your browser. No setup or GPU required.

**Would you wait for a cache hit?** Node A can reuse 90% of a prompt but has a 120 ms queue. Node B is idle with an empty cache. Try reducing A’s wait until the decision flips.

## Pick an experiment

| Open in browser | Try this |
| --- | --- |
| [Cache routing](https://maxcat1208.github.io/InferenceLab/#routing/en) | Reduce A’s wait to 70 ms for a tie, then try 20 ms to see A win. |
| [Speculative decoding](https://maxcat1208.github.io/InferenceLab/#speculative/en) | Compare the two 90% presets. Which batch size makes verification too expensive? |
| [Benchmark analyzer](https://maxcat1208.github.io/InferenceLab/#benchmark/en) | At concurrency 4, throughput rises 18.8% while P95 time to first token rises from 108 to 203 ms. Inspect the distribution. |
| [Qwen4 dual drafts](https://maxcat1208.github.io/InferenceLab/#scheduler/en) | Select **First four**. Count how many queues each policy serves. |
| [Prefix cache](https://maxcat1208.github.io/InferenceLab/#prefix/en) | Try `ABCD`, `ABCX` and `XBCD`. Why can changing one page cost four hits? |
| [Top-K ties](https://maxcat1208.github.io/InferenceLab/#topk/en) | Change K from 2 to 3. Does reversing traversal still change which items qualify? |
| [Paired scores](https://maxcat1208.github.io/InferenceLab/#paired/en) | Both runs score 4/8. Mark Q3 correct in B and watch the flip rate fall from 50% to 37.5%. |
| [Tool replay](https://maxcat1208.github.io/InferenceLab/#replay/en) | Compare redelivery and double emission. Which counter first reveals the difference? |

The presets use synthetic data. Simulations illustrate trade-offs and cannot predict hardware performance. The benchmark analyzer can also compare two numeric CSV files locally in your browser.

**[All experiments and tests](https://github.com/maxcat1208/InferenceLab/tree/showcase/inference-experiments)** · [Offline HTML](https://github.com/maxcat1208/InferenceLab/blob/showcase/inference-experiments/lab.html) · [CSV format and samples](https://github.com/maxcat1208/InferenceLab/blob/showcase/inference-experiments/experiments/benchmark-analyzer/README.md)

The full lab lives on `showcase/inference-experiments`. Download `lab.html` from that branch to run it offline. The default `main` branch contains the scheduling study below.

## Qwen4 dual-draft scheduling

We encountered a scheduling problem while serving **Qwen4-35B-A3B** with two speculative drafters, MTP and DFlash2.

### How can two alternating queues leave a request waiting?

Suppose the server switches drafter each turn. It also alternates between reading a prompt (*prefill*) and generating a reply (*decode*). If both decisions follow the same clock, one drafter can always land on prefill and the other on decode.

![A 16-turn synthetic trace. Sharing phase state serves the four queues 8, 0, 0, 8 times. Separate phase state serves each queue four times.](timeline.svg)

In this example, the text reply gets **zero turns out of 16** even though it is ready from the start. Let each drafter remember its own next phase and all four queues get a turn within the first four decisions.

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
