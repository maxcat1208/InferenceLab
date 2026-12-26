"""Assemble the offline file and the GitHub Pages entry from the same sources."""
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODULES = ("cache-routing/routing", "speculative-decoding/speculative", "benchmark-analyzer/analyzer")


def read(path):
    return (ROOT / path).read_text(encoding="utf-8").rstrip()


def render():
    page = read("web/lab.template.html")
    styles = [read(f"experiments/{name}.css") for name in MODULES]
    scripts = [read(f"experiments/{name}.js") for name in MODULES]
    scripts += [read("web/queues.js"), read("web/app.js")]
    if any("</script" in s.lower() for s in scripts) or any("</style" in s.lower() for s in styles):
        raise ValueError("Unexpected closing tag in module")
    for marker, parts in [("/* LAB_STYLES */", styles), ("/* LAB_SCRIPTS */", scripts)]:
        if page.count(marker) != 1:
            raise ValueError("Missing or repeated template marker")
        page = page.replace(marker, "\n\n".join(parts))
    return (page + "\n").encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify generated files without writing")
    args = parser.parse_args()
    page = render()
    outputs = {"lab.html": page, "docs/index.html": page,
               "docs/.nojekyll": b"", "docs/LICENSE": (read("LICENSE") + "\n").encode("utf-8")}
    for name, data in outputs.items():
        path = ROOT / name
        if args.check:
            if not path.is_file() or path.read_bytes().replace(b"\r\n", b"\n") != data:
                raise SystemExit(f"Stale {name}. Run python -B build_lab.py")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    print("Offline lab and Pages files " + ("verified." if args.check else "built."))


if __name__ == "__main__":
    main()
