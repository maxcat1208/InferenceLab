"""Small cost model for speculative decoding. All inputs are synthetic."""
from __future__ import annotations

import argparse
from dataclasses import dataclass

LIMIT = 8


@dataclass(frozen=True)
class Result:
    length: int
    committed: float
    draft_cost: float
    verify_cost: float

    @property
    def cost(self) -> float:
        return self.draft_cost + self.verify_cost

    @property
    def speedup(self) -> float:
        return self.committed / self.cost


def evaluate(length=4, accept=80, draft=10, verify=10, batch=1) -> Result:
    """Expected tokens per sequence and round cost in baseline batch steps."""
    for name, value, lo, hi in (
        ("length", length, 0, LIMIT), ("accept", accept, 0, 100),
        ("draft", draft, 0, 100), ("verify", verify, 0, 100),
        ("batch", batch, 1, 32),
    ):
        if type(value) is not int or not lo <= value <= hi:
            raise ValueError(f"{name} must be an integer in [{lo}, {hi}]")

    # A correction or bonus token is committed even if the draft is empty.
    committed, survival = 1.0, 1.0
    for _ in range(length):
        survival *= accept / 100
        committed += survival
    # Toy scaling rule. Both costs are paid for the full proposal.
    draft_cost = length * draft / 100
    verify_cost = 1 + length * verify * (batch + 7) / 800
    return Result(length, committed, draft_cost, verify_cost)


def sweep(accept=80, draft=10, verify=10, batch=1) -> tuple[list[Result], Result]:
    """Compare every candidate with ordinary decoding at length zero."""
    rows = [evaluate(k, accept, draft, verify, batch) for k in range(LIMIT + 1)]
    best = rows[0]
    for row in rows[1:]:
        if row.speedup > best.speedup + 1e-12:
            best = row
    return rows, best


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--length", type=int, default=4, help="draft length, 0 to 8")
    parser.add_argument("--accept", type=int, default=80, help="conditional acceptance, percent")
    parser.add_argument("--draft", type=int, default=10, help="cost per draft token, percent")
    parser.add_argument("--verify", type=int, default=10, help="extra cost per position at batch 1, percent")
    parser.add_argument("--batch", type=int, default=1, help="fixed batch size, 1 to 32")
    args = vars(parser.parse_args(argv))
    try:
        selected = evaluate(**args)
        rows, best = sweep(args["accept"], args["draft"], args["verify"], args["batch"])
    except ValueError as exc:
        parser.error(str(exc))
    print("K   committed   draft   verify    cost   speedup")
    for row in rows:
        print(f"{row.length}   {row.committed:9.4f}   {row.draft_cost:5.2f}   "
              f"{row.verify_cost:6.3f}   {row.cost:5.3f}   {row.speedup:6.3f}x")
    print(f"Selected K={selected.length} ({selected.speedup:.3f}x)   "
          f"Best K={best.length} ({best.speedup:.3f}x)")


if __name__ == "__main__":
    main()
