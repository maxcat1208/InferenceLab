# InferenceLab

**English** · [简体中文](README.zh-CN.md) · [Usage terms](LICENSE)

## Four inference experiments you can change

Two evaluations each get four out of eight answers right. **Half the items change their verdict.** Which ones? Change a score, reverse a ranking tie, edit one page of a prompt or replay a tool call to see the effect.

**[Download the interactive lab](lab.html)** using the file view's download button. Open the saved file in a browser and select **EN** for English. The page works offline. The Python examples use only the standard library and synthetic inputs.

| Experiment | Try it | What changes? |
| --- | --- | --- |
| [Paired scores](experiments/paired-eval/README.md) | Toggle B's answer to Q3. | The initial flip rate is 50%. Correcting Q3 drops it to 37.5%. |
| [Top-K ties](experiments/topk-ties/README.md) | Change K from 2 to 3. | At K=2, the two traversal orders select values summing to 3 and 9. At K=3, only their order differs. |
| [Prefix cache](experiments/prefix-cache/README.md) | Start with `ABCD`, then try `ABCX` and `XBCD`. | With four warm pages, the cache reuses 4, 3 and 0 pages respectively. |
| [Tool replay](experiments/tool-replay/README.md) | Compare redelivery with double emission. | Both produce two emissions and one simulated action. The delivery counts reveal where the duplicate appeared. |

### Reproduce the examples

Use Python 3.10+ from the repository root. [The test runner](check_all.py) covers all four experiments and the original dual-draft scheduler below.

```sh
git clone --single-branch --branch showcase/inference-experiments https://github.com/maxcat1208/InferenceLab.git
cd InferenceLab
python -B check_all.py
python -B experiments/paired-eval/paired.py --ids
python -B experiments/topk-ties/topk.py
python -B experiments/prefix-cache/prefix_cache.py
python -B experiments/tool-replay/tool_replay.py --case transport --trace
```

These examples illustrate decisions and counts. No model, GPU, external tool or service is used. For noncommercial study, research and evaluation under the [usage terms](LICENSE). Commercial use requires prior written permission.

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
