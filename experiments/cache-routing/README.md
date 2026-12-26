# When does queueing outweigh a warm cache?

**English** · [简体中文](README.zh-CN.md) · [Usage terms](LICENSE)

One prompt can run on either of two nodes. A can reuse 90% of the prompt, but its queue is busy. B has no cached prefix and no queue. Where can prefill finish sooner?

| Node | Queue wait | Prefix reused | Cold prefill | Remaining prefill | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 120 ms | 90% | 100 ms | 10 ms | 130 ms |
| B | 0 ms | 0% | 80 ms | 80 ms | 80 ms |

**Choose B.** A saves 70 ms on prefill compared with B, then spends an extra 120 ms waiting. B finishes prefill 50 ms earlier in this model.

## Try three queue lengths

Run the [simulator](routing.py) and [tests](test_routing.py) from this directory with Python 3.10+ and its standard library.

```sh
python -B routing.py
python -B routing.py --a 70 90 100
python -B routing.py --a 20 90 100
python -B -m unittest -v
```

The first command prints the default scenario.

```text
A  queue=120 ms  prefill=10 ms  total=130 ms
B  queue=0 ms  prefill=80 ms  total=80 ms
winner=B  gap=50 ms
tie at A queue=70 ms (algebraic)
```

At 70 ms of queueing on A, both nodes finish at 80 ms. At 20 ms, A wins by 50 ms. The cache contents never changed.

Use `--a` and `--b` to set each node's three integer inputs in order. Queue wait and cold prefill are each 0–300 ms. Reusable prefix share is 0–100% of this prompt. A node's cold prefill cost is how long that node would spend processing the entire prompt without reuse.

## Find the boundary

1. Remaining prefill = cold prefill × (1 − reusable share / 100).
2. Total = queue wait + remaining prefill. Select the smaller total and report equal costs as a tie.
3. Hold the other five inputs fixed. A ties when its queue wait equals B's total minus A's remaining prefill.

A negative boundary means B wins even when A has no queue. A boundary above 300 ms means A wins throughout the slider range. A fractional boundary can fall between two integer slider positions. The [browser controls](routing.js) and Python both compare integer hundredths of a millisecond.

This experiment uses synthetic inputs and a linear prefill cost. It assumes known waits and a stable cached prefix. It omits cache lookup, transfer, batching, contention, decode and network cost. It estimates time through prefill for one request. It does not measure first-token latency or fleet throughput.

Commercial use requires prior written permission under the [usage terms](LICENSE).
