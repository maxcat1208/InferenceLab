"""Run the Python suites and check generated files. Use --all for browser logic tests."""
from pathlib import Path
import argparse
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parent
GROUPS = (".", "paired-eval", "topk-ties", "prefix-cache", "tool-replay",
          "cache-routing", "speculative-decoding")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="also run the JavaScript tests with Node.js 20+")
    args = parser.parse_args()
    subprocess.run([sys.executable, "-B", "build_lab.py", "--check"], cwd=ROOT, check=True)
    suite = unittest.TestSuite()
    for name in GROUPS:
        directory = ROOT if name == "." else ROOT / "experiments" / name
        # Each directory is independently runnable and has its own import root.
        tests = unittest.TestLoader().discover(str(directory), pattern="test_*.py")
        count = tests.countTestCases()
        if not count:
            raise SystemExit(f"No tests discovered in {directory.name}")
        print(f"{'scheduler + benchmark CLI' if name == '.' else name}: {count}", flush=True)
        suite.addTests(tests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():
        raise SystemExit(1)
    if args.all:
        subprocess.run(["node", "--test", "web/test_lab.js",
                        "experiments/benchmark-analyzer/test_analyzer.js"], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
