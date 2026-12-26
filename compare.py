"""Show how a global phase preference can get locked to drafter rotation."""
import argparse
from itertools import islice

from demo import Request, simulate


def workload(chunks, size):
    # Equal demand for prefill and decode on both sides of the scheduler.
    return (
        Request("text-prompt", "text", chunks * size, 1),
        Request("code-prompt", "code", chunks * size, 1),
        Request("text-reply", "text", 0, chunks),
        Request("code-reply", "code", 0, chunks),
    )


def experiment(chunks=8, size=2048):
    jobs = workload(chunks, size)
    for independent in (False, True):
        trace = simulate(jobs, chunk=size, per_draft=independent)
        yield list(islice(trace, 2 * chunks))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chunks", type=int, default=8, help="chunks per prompt (2-10000)")
    args = parser.parse_args()
    if not 2 <= args.chunks <= 10000:
        parser.error("--chunks must be between 2 and 10000")
    control, separate = experiment(args.chunks)
    print("Decision trace (first 8 turns)")
    print(f"{'tick':>4}   {'shared phase':<18} per-draft phase")
    for a, b in zip(control[:8], separate[:8]):
        print(f"{a.tick:4}   {a.name:<18} {b.name}")
    print(f"\nService turns within the first {len(control)} decisions")
    for job in workload(args.chunks, 2048):
        hits = [sum(e.name == job.name for e in t) for t in (control, separate)]
        print(f"{job.name:<14} shared={hits[0]:>5}     per-draft={hits[1]:>5}")


if __name__ == "__main__":
    main()
