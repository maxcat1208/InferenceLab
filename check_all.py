"""Run the scheduling checks and all four independent experiment suites."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent
GROUPS = (".", "paired-eval", "topk-ties", "prefix-cache", "tool-replay")


def main():
    suite = unittest.TestSuite()
    for name in GROUPS:
        directory = ROOT if name == "." else ROOT / "experiments" / name
        # Each directory is independently runnable and has its own import root.
        tests = unittest.TestLoader().discover(str(directory), pattern="test_*.py")
        count = tests.countTestCases()
        if not count:
            raise SystemExit(f"No tests discovered in {directory.name}")
        print(f"{'scheduler' if name == '.' else name}: {count}", flush=True)
        suite.addTests(tests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():
        raise SystemExit(1)


if __name__ == "__main__":
    main()
