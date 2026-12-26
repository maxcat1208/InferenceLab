"""Compare two hypothetical destinations for a single prompt. No network or GPU."""
from __future__ import annotations

import argparse
from dataclasses import dataclass


@dataclass(frozen=True)
class Node:
    queue_ms: int
    hit_pct: int
    cold_ms: int

    def __post_init__(self):
        for name, limit in (("queue_ms", 300), ("hit_pct", 100), ("cold_ms", 300)):
            value = getattr(self, name)
            if type(value) is not int or not 0 <= value <= limit:
                raise ValueError(f"{name} must be an integer from 0 to {limit}")

    # Use hundredths of a millisecond throughout, including at the tie boundary.
    @property
    def prefill(self) -> int:
        return self.cold_ms * (100 - self.hit_pct)

    @property
    def total(self) -> int:
        return self.queue_ms * 100 + self.prefill


@dataclass(frozen=True)
class Decision:
    winner: str
    gap: int
    tie_queue_a: int


def compare(a: Node, b: Node) -> Decision:
    delta = a.total - b.total
    winner = "B" if delta > 0 else "A" if delta < 0 else "tie"
    # Hold all values constant except A's queue. Never clamp negative boundaries.
    return Decision(winner, abs(delta), b.total - a.prefill)


def ms(ticks: int) -> str:
    return f"{ticks / 100:.2f}".rstrip("0").rstrip(".")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key, example in (("a", (120, 90, 100)), ("b", (0, 0, 80))):
        parser.add_argument(
            f"--{key}", type=int, nargs=3, default=example,
            metavar=("QUEUE_MS", "HIT_PCT", "COLD_MS"),
            help="queue wait, reusable prefix share, uncached prefill cost",
        )
    args = parser.parse_args()
    try:
        a, b = Node(*args.a), Node(*args.b)
    except ValueError as exc:
        parser.error(str(exc))

    for name, node in (("A", a), ("B", b)):
        print(f"{name}  queue={node.queue_ms} ms  prefill={ms(node.prefill)} ms  "
              f"total={ms(node.total)} ms")
    result = compare(a, b)
    print(f"winner={result.winner}  gap={ms(result.gap)} ms")
    print(f"tie at A queue={ms(result.tie_queue_a)} ms (algebraic)")
    if result.tie_queue_a < 0:
        print("B wins even when A has no queue.")
    elif result.tie_queue_a > 30000:
        print("A wins throughout the available queue range.")


if __name__ == "__main__":
    main()
