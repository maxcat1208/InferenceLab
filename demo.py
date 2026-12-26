"""Deterministic, hardware-free illustration of per-draft phase scheduling."""
from collections import deque
from dataclasses import dataclass, replace

DRAFTS = ("MTP", "DFlash2")
PHASES = ("prefill", "decode")


@dataclass(frozen=True)
class Request:
    name: str
    kind: str
    prompt: int
    output: int
    ready_at: int = 0

    @property
    def draft(self):
        # Synthetic task labels stand in for a server-side classifier.
        return "DFlash2" if self.kind == "code" else "MTP"


@dataclass(frozen=True)
class Event:
    tick: int
    draft: str
    phase: str
    name: str
    tokens: int


def simulate(requests, chunk=2048, *, per_draft=True):
    """Run one request per turn. A tick is a decision, not wall-clock time."""
    waiting = deque(sorted(requests, key=lambda r: r.ready_at))
    if chunk < 1 or any(r.prompt < 0 or r.output < 1 or r.ready_at < 0 for r in waiting):
        raise ValueError("Check chunk size, request lengths and readiness")
    if len({r.name for r in waiting}) != len(waiting):
        raise ValueError("Request names must be unique")

    queues = {(d, p): deque() for d in DRAFTS for p in PHASES}
    drafts = deque(DRAFTS)
    # The control intentionally shares one preference across both drafters.
    shared = deque(PHASES)
    phases = {d: deque(PHASES) if per_draft else shared for d in DRAFTS}

    def enqueue(r):
        queues[r.draft, "prefill" if r.prompt else "decode"].append(r)

    tick = 0
    while waiting or any(queues.values()):
        if not any(queues.values()):
            tick = max(tick, waiting[0].ready_at)
        while waiting and waiting[0].ready_at <= tick:
            enqueue(waiting.popleft())

        draft = next(d for d in drafts if any(queues[d, p] for p in PHASES))
        phase = next(p for p in phases[draft] if queues[draft, p])
        drafts.remove(draft)
        drafts.append(draft)
        phases[draft].remove(phase)
        phases[draft].append(phase)

        r = queues[draft, phase].popleft()
        if phase == "prefill":
            n = min(chunk, r.prompt)
            r = replace(r, prompt=r.prompt - n)
        else:
            n = 1  # One synthetic output token. No model or acceptance simulation.
            r = replace(r, output=r.output - n)
        if r.output:
            enqueue(r)
        yield Event(tick, draft, phase, r.name, n)
        tick += 1


EXAMPLE = (
    Request("document", "text", 5000, 1),
    Request("function", "code", 160, 3),
    Request("answer", "text", 0, 2),
    Request("tool", "structured", 80, 1, ready_at=5),
)


if __name__ == "__main__":
    print("tick  draft    phase    request   tokens")
    for e in simulate(EXAMPLE):
        print(f"{e.tick:>4}  {e.draft:<7}  {e.phase:<7}  {e.name:<9} {e.tokens:>5}")
