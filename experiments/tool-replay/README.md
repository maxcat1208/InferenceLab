# A tool call appeared twice. Which layer repeated it?

**English** · [简体中文](README.zh-CN.md) · [LICENSE](LICENSE)

One fictional tool, `paint_dot`, accepts a color. Two identical blue calls reach the consumer. Did a delivery repeat, did the decoder emit twice, or did two distinct requests happen to ask for blue?

The first two scenarios below both yield two emissions and one action. **The first difference is the delivery count.** The third scenario uses different IDs. Suppressing repeated colors would discard a legitimate action.

## Run

Use Python 3.10 or later in this directory. [The simulator](tool_replay.py) uses synthetic events and the standard library. Its only simulated action is incrementing an in-memory counter. It invokes no tools and makes no network requests.

```sh
python tool_replay.py
python tool_replay.py --case transport --trace
python tool_replay.py --case decoder --trace
python -m unittest -v
```

```text
case source delivered parsed emitted actions replay conflict rejected
transport 1 2 2 2 1 1 0 0
decoder 1 1 1 2 1 1 0 0
distinct 2 2 2 2 2 0 0 0
truncated 1 1 0 0 0 0 0 1
conflict 2 2 2 2 1 0 1 0
```

## Read the counters

| Column | Unit |
| --- | --- |
| source | Call attempts supplied by the synthetic producer, including incomplete attempts |
| delivered | Deliveries of a whole attempt, including its ordered fragments and end status |
| parsed | Deliveries with a nonempty ID, an end event and a valid argument object |
| emitted | Decoded calls passed to the consumer, including any deliberately injected copies |
| actions | First valid emission for each ID in this stream |
| replay | Later emissions with the same ID and decoded color |
| conflict | Later emissions with the same ID and a different color, blocked without replacing the original |
| rejected | Deliveries rejected before emission |

Every delivery either parses or is rejected. Every emission contributes to exactly one of `actions`, `replay` and `conflict`.

## Locate the difference

- **transport** delivers source attempt A twice. The decoder emits once per delivery.
- **decoder** delivers A once and deliberately emits its decoded result twice.
- **distinct** delivers A and B with equal colors. Each ID counts once.
- **truncated** ends before the JSON object closes. No call is emitted.
- **conflict** reuses A with a different color. The first accepted color stays in effect.

Use `--case` with any row name and `--trace` to follow the IDs. The [tests](test_tool_replay.py) also check missing end events, changed fragment boundaries, repeated JSON keys and mixed sources of duplication.

## Scope

One simulation processes a single sequential stream with stable IDs. Each delivery carries a complete sequence of available fragments. The example does not model partial network retries, concurrent consumers, crashes or durable storage. A new stream starts with an empty ID table. These counts alone cannot establish the cause of a real incident or guarantee exactly-once execution.

For noncommercial study, research and evaluation under the [usage terms](LICENSE). Commercial use requires prior written permission.
