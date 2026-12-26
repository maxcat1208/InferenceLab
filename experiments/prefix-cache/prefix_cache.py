"""Replay synthetic full-page requests against a prefix-closed KV cache."""
from __future__ import annotations

import argparse
from collections import OrderedDict
from dataclasses import dataclass
import re


@dataclass(frozen=True)
class Result:
    request: str
    hits: int
    evicted: tuple[str, ...]

    @property
    def mask(self) -> str:
        return "H" * self.hits + "M" * (len(self.request) - self.hits)


class PrefixCache:
    """Store a page by its entire prefix. Keep parents of all resident pages."""

    def __init__(self, capacity: int, policy: str = "lru"):
        if type(capacity) is not int or capacity < 0:
            raise ValueError("Capacity must be a nonnegative integer")
        if policy not in ("lru", "fifo"):
            raise ValueError("Choose lru or fifo")
        self.capacity = capacity
        self.policy = policy
        self._pages: OrderedDict[str, None] = OrderedDict()

    @property
    def resident(self) -> tuple[str, ...]:
        return tuple(self._pages)

    def _victim(self, request: str) -> str:
        # The path being admitted is protected. Only leaves can be removed
        # without disconnecting children. The oldest eligible leaf goes first.
        parents = {key[:-1] for key in self._pages}
        return next(key for key in self._pages
                    if key not in parents and not request.startswith(key))

    def replay(self, request: str) -> Result:
        if not isinstance(request, str) or not re.fullmatch("[A-Z]+", request):
            raise ValueError("Use one or more uppercase ASCII letters per request")

        # Count only consecutive matches present before we admit new pages.
        hits = 0
        for depth in range(1, min(len(request), self.capacity) + 1):
            key = request[:depth]
            if key not in self._pages:
                break
            hits += 1
            if self.policy == "lru":
                self._pages.move_to_end(key)

        evicted = []
        # For a request longer than capacity, keep the longest prefix that fits.
        for depth in range(hits + 1, min(len(request), self.capacity) + 1):
            if len(self._pages) == self.capacity:
                victim = self._victim(request)
                del self._pages[victim]
                evicted.append(victim)
            self._pages[request[:depth]] = None
        return Result(request, hits, tuple(evicted))


def replay_cases(warm: str, requests: list[str], capacity: int,
                 policy: str = "lru", chain: bool = False) -> list[Result]:
    cache = PrefixCache(capacity, policy)
    cache.replay(warm)
    results = []
    for request in requests:
        if not chain and results:
            cache = PrefixCache(capacity, policy)
            cache.replay(warm)
        results.append(cache.replay(request))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("requests", nargs="*", default=["ABCD", "ABCX", "XBCD"])
    parser.add_argument("--warm", default="ABCD", help="initial full pages")
    parser.add_argument("--capacity", type=int, default=4, help="resident page limit")
    parser.add_argument("--policy", choices=["lru", "fifo"], default="lru",
                        help="eviction order among eligible leaves")
    parser.add_argument("--chain", action="store_true",
                        help="carry cache state forward across requests")
    args = parser.parse_args()
    try:
        results = replay_cases(args.warm, args.requests, args.capacity, args.policy, args.chain)
    except ValueError as exc:
        parser.error(str(exc))

    mode = "chained" if args.chain else "independent"
    print(f"warm={args.warm}  capacity={args.capacity}  policy={args.policy}  mode={mode}")
    for row in results:
        removed = ",".join(row.evicted) or "-"
        print(f"{row.request}  {row.mask}  hits={row.hits}/{len(row.request)}  evicted={removed}")


if __name__ == "__main__":
    main()
