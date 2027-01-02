#!/usr/bin/env python3
"""Downloads every file under the given folders from OneDrive (see hydrate.py for why), then exits 0.
Usage: hydrate_all.py FOLDER [FOLDER ...]"""
import os
import sys

from hydrate import allow_downloads


def main():
    allow_downloads()
    n = size = 0
    for top in sys.argv[1:]:
        for root, dirs, files in os.walk(top):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for name in files:
                if name == ".DS_Store" or name.endswith(".fetch"):
                    continue
                try:
                    with open(os.path.join(root, name), "rb") as f:
                        while chunk := f.read(1 << 20):
                            size += len(chunk)
                except Exception as e:
                    print(f"{type(e).__name__}: {e}", file=sys.stderr)
                    return 1
                n += 1
    print(f"read {n} files, {size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
