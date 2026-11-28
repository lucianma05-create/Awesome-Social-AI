#!/usr/bin/env python3
"""Validate the catalogue, run regression tests, and check or rebuild both READMEs and INDEX.md.

Run from any directory with Python 3.10+; no third-party packages are needed.
"""

import argparse
from pathlib import Path
import subprocess
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fix", action="store_true", help="rebuild READMEs and INDEX.md after validation and tests pass")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    commands = [
        ["scripts/validate_metadata.py", "--strict", "--paper-dir", "paper"],
        ["-m", "unittest", "discover", "-s", "tests"],
        ["scripts/render_readme_catalog.py"] + ([] if args.fix else ["--check"]),
    ]
    for command in commands:
        result = subprocess.run([sys.executable, *command], cwd=root)
        if result.returncode:
            return result.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
