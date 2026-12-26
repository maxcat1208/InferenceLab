"""Trace synthetic calls to a fictional paint_dot tool. No tool is invoked."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import json


@dataclass(frozen=True)
class Call:
    call_id: str
    fragments: tuple[str, ...]
    finished: bool = True


@dataclass(frozen=True)
class Scenario:
    source: tuple[Call, ...]
    delivery_order: tuple[int, ...]  # Indices into source, one per delivery.
    copies_per_parse: int = 1  # Two simulates a decoder emitting one result twice.


BLUE = ('{"col', 'or":"bl', 'ue"}')
GOLD = ('{"color":', '"gold"}')
A = Call("A", BLUE)
CASES = {
    "transport": Scenario((A,), (0, 0)),
    "decoder": Scenario((A,), (0,), copies_per_parse=2),
    "distinct": Scenario((A, Call("B", BLUE)), (0, 1)),
    "truncated": Scenario((Call("A", BLUE[:-1]),), (0,)),
    "conflict": Scenario((A, Call("A", GOLD)), (0, 1)),
}


@dataclass
class Counts:
    source: int
    delivered: int = 0
    parsed: int = 0
    emitted: int = 0
    actions: int = 0
    replay: int = 0
    conflict: int = 0
    rejected: int = 0


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Repeated JSON key")
    return obj


def decode(call: Call) -> str:
    """Only accept a finished call containing one valid color."""
    if not call.finished or not call.call_id.strip():
        raise ValueError("Missing end event or call ID")
    obj = json.loads("".join(call.fragments), object_pairs_hook=unique_object)
    if not isinstance(obj, dict) or set(obj) != {"color"} or obj["color"] not in ("blue", "gold"):
        raise ValueError("Expected one supported color")
    return obj["color"]


def simulate(scene: Scenario, trace: bool = False) -> Counts:
    """One sequential stream. An ID is reserved only after a valid emission."""
    if type(scene.copies_per_parse) is not int or scene.copies_per_parse < 1:
        raise ValueError("Expected a positive integer emission count")
    counts = Counts(source=len(scene.source))
    accepted: dict[str, str] = {}
    for index in scene.delivery_order:
        if type(index) is not int or not 0 <= index < len(scene.source):
            raise ValueError("Unknown source index")
        call = scene.source[index]
        counts.delivered += 1
        if trace:
            print(f"  source[{index}] -> delivery {counts.delivered}, ID {call.call_id}")
        try:
            color = decode(call)
        except ValueError:
            counts.rejected += 1
            if trace:
                print("    rejected before emission")
            continue
        counts.parsed += 1
        for _ in range(scene.copies_per_parse):
            counts.emitted += 1
            if call.call_id not in accepted:
                accepted[call.call_id] = color
                counts.actions += 1  # The entire simulated effect.
                decision = "count action"
            elif accepted[call.call_id] == color:
                counts.replay += 1
                decision = "skip replay"
            else:
                counts.conflict += 1
                decision = "block conflict"
            if trace:
                print(f"    emission {counts.emitted}: {color} -> {decision}")
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=CASES, help="run only the named scenario")
    parser.add_argument("--trace", action="store_true", help="show each delivery and decision")
    args = parser.parse_args()
    fields = tuple(Counts.__annotations__)
    print("case " + " ".join(fields))
    for name, scene in CASES.items():
        if args.case and args.case != name:
            continue
        counts = simulate(scene, trace=args.trace)
        print(name, *(getattr(counts, key) for key in fields))


if __name__ == "__main__":
    main()
