#!/usr/bin/env python3
"""Keeps the newest KEEP numbered dashboards in a project's releases/ folder and moves older ones to an archive
folder on this Mac, outside OneDrive. Nothing is deleted.

    tidy.py RELEASES_FOLDER KEEP ARCHIVE_FOLDER

Numbered dashboards are files named <anything>_v<N>.html. releases/versions.json and anything else stay.
Moved files go to ARCHIVE_FOLDER/versions tidy YYYY-MM-DD/, with a list of what moved.
"""
import re
import shutil
import sys
import time
from pathlib import Path

from hydrate import allow_downloads

NUMBERED = re.compile(r"_v(\d+)\.html$")


def main():
    releases, keep, archive = Path(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3])
    files = sorted((p for p in releases.glob("*.html") if NUMBERED.search(p.name)),
                   key=lambda p: int(NUMBERED.search(p.name).group(1)), reverse=True)
    moves = files[keep:]
    if not moves:
        return 0
    allow_downloads()
    folder = archive / f"versions tidy {time.strftime('%Y-%m-%d')}"
    folder.mkdir(parents=True, exist_ok=True)
    listing = folder / "MOVED FILES.txt"
    with listing.open("a") as log:
        if listing.stat().st_size == 0:
            log.write(f"Moved out of {releases} by the dashboard upload, which keeps the newest {keep}. Nothing was deleted.\n"
                      "To restore one, copy it back into that folder.\n\n")
        for p in moves:
            size = p.stat().st_size
            dest = folder / p.name
            shutil.move(str(p), str(dest))
            if not dest.exists() or dest.stat().st_size != size:
                print(f"stopped: {dest} was not written in full")
                return 1
            log.write(f"{time.strftime('%Y-%m-%d %H:%M')}  {size / 1e6:7.1f} MB  {p.name}\n")
    print(f"moved {len(moves)} older numbered dashboards to {folder}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
