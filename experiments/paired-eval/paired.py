"""Compare paired binary evaluation results by item ID. Standard library only."""
from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

HERE = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Comparison:
    correct_both: int
    wrong_both: int
    gained: tuple[str, ...]
    lost: tuple[str, ...]

    @property
    def total(self) -> int:
        return self.correct_both + self.wrong_both + len(self.gained) + len(self.lost)

    @property
    def flip_rate(self) -> float:
        return (len(self.gained) + len(self.lost)) / self.total

    @property
    def delta(self) -> float:
        return (len(self.gained) - len(self.lost)) / self.total


def read_run(stream: TextIO) -> dict[str, int]:
    reader = csv.reader(stream, strict=True)
    if next(reader, None) != ["item_id", "correct"]:
        raise ValueError("Expected exactly two columns: item_id,correct")
    scores = {}
    for row in reader:
        if len(row) != 2:
            raise ValueError(f"Expected two fields at line {reader.line_num}")
        key, value = (s.strip() for s in row)
        if not key or not key.isprintable() or key in scores:
            raise ValueError(f"Invalid or repeated item ID at line {reader.line_num}")
        if value not in {"0", "1"}:
            raise ValueError(f"Expected a 0 or 1 at line {reader.line_num}")
        scores[key] = int(value)
    if not scores:
        raise ValueError("The run contains no items")
    return scores


def compare(a: dict[str, int], b: dict[str, int]) -> Comparison:
    if not a or a.keys() != b.keys():
        raise ValueError(
            "Runs must cover the same nonempty set of items "
            f"(only in A: {len(a.keys() - b.keys())}, only in B: {len(b.keys() - a.keys())})"
        )
    if any(type(x) is not int or x not in (0, 1) for run in (a, b) for x in run.values()):
        raise ValueError("Only binary scores are supported")
    return Comparison(
        correct_both=sum(a[k] == b[k] == 1 for k in a),
        wrong_both=sum(a[k] == b[k] == 0 for k in a),
        gained=tuple(sorted(k for k in a if a[k] < b[k])),
        lost=tuple(sorted(k for k in a if a[k] > b[k])),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path, nargs="*", help="two CSV files, A then B")
    parser.add_argument("--ids", action="store_true", help="also print the changed item IDs")
    args = parser.parse_args()
    paths = args.runs or [HERE / "a.csv", HERE / "b.csv"]
    if len(paths) != 2:
        parser.error("Supply both runs or neither to use the example")
    try:
        with paths[0].open(encoding="utf-8-sig", newline="") as f:
            a = read_run(f)
        with paths[1].open(encoding="utf-8-sig", newline="") as f:
            b = read_run(f)
        result = compare(a, b)
    except (ValueError, csv.Error, OSError) as exc:
        parser.error(str(exc))

    for label, scores in (("A", a), ("B", b)):
        print(f"{label}: {sum(scores.values())}/{result.total} correct")
    print(f"Both correct: {result.correct_both}    Both wrong: {result.wrong_both}")
    print(f"Gained: {len(result.gained)}    Lost: {len(result.lost)}")
    print(f"Accuracy change: {result.delta * 100:+.1f} percentage points")
    print(f"Items that flipped: {len(result.gained) + len(result.lost)}/{result.total} "
          f"({result.flip_rate:.1%})")
    if args.ids:
        print("Wrong to correct:", ", ".join(result.gained) or "-")
        print("Correct to wrong:", ", ".join(result.lost) or "-")


if __name__ == "__main__":
    main()
