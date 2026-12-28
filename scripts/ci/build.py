"""Read the package manager from the pinned source checkout."""
import argparse
from pathlib import Path

from pnpm import upstream_pnpm


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("pnpm",))
    parser.parse_args()
    print(upstream_pnpm(Path("upstream/package.json")))
