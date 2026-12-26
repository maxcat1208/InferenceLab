"""Compare two tie rules on synthetic integer scores, keeping item IDs fixed."""
from __future__ import annotations

import argparse
from collections.abc import Sequence


def select(
    scores: Sequence[int],
    order: Sequence[int],
    k: int,
    *,
    tie: str = "index",
) -> tuple[int, ...]:
    """Return original item IDs in descending score order.

    'first' keeps the encounter order of tied items. 'index' always uses
    the lower original ID first, including at the cutoff.
    """
    n = len(scores)
    if any(type(x) is not int for x in scores):
        raise ValueError("Scores must be integers")
    if type(k) is not int or not 1 <= k <= n:
        raise ValueError("K must be at least 1 and at most the number of items")
    if (len(order) != n or any(type(i) is not int for i in order)
            or set(order) != set(range(n))):
        raise ValueError("Order must contain each original index exactly once")
    if tie == "first":
        # Python's stable sort keeps the traversal order within each tie.
        ranked = sorted(order, key=lambda i: -scores[i])
    elif tie == "index":
        ranked = sorted(order, key=lambda i: (-scores[i], i))
    else:
        raise ValueError("Choose 'first' or 'index' for tie breaking")
    return tuple(ranked[:k])


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scores", type=int, nargs="+", default=[9, 7, 7, 2],
                        help="integer ranking scores, one per item")
    parser.add_argument("--values", type=int, nargs="+", default=[1, 2, 8, 4],
                        help="integer payloads in the same original index order")
    parser.add_argument("-k", "--k", type=int, default=2, help="number to select")
    parser.add_argument("--order", type=int, nargs="+",
                        help="permutation of original IDs, compared with its reverse")
    args = parser.parse_args(argv)
    scores, values = args.scores, args.values
    if len(scores) != len(values):
        parser.error("Supply one value per score")
    order = args.order if args.order is not None else list(range(len(scores)))
    try:
        for rule in ("first", "index"):
            for scan in (order, order[::-1]):
                ids = select(scores, scan, args.k, tie=rule)
                selected = [scores[i] for i in ids]
                total = sum(values[i] for i in ids)
                print(f"{rule} | scan {scan} | IDs {list(ids)} | scores {selected} | sum {total}")
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
