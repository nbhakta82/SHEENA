#!/usr/bin/env python3
"""Makes a download of a folder in the website repository, for projects of kind "folders".

    zip_folder.py FOLDER ZIP_PATH INFO_JS VARIABLE

Writes ZIP_PATH (everything in FOLDER under a top folder named like the zip) and INFO_JS, a small script that sets
window.VARIABLE to the date, number of files, size and status (the first "Draft N" in FOLDER/KIT-STATUS.md,
STATUS.md or README.md), for
the web page to show. Both are rewritten only when the folder's contents change, so an unchanged folder makes no new
commit, and two Macs make the same file.
"""
import hashlib
import json
import re
import sys
import time
import zipfile
from pathlib import Path

SKIP = {".DS_Store", "__pycache__"}


def main():
    folder, zpath, info, var = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
    files = sorted(p for p in folder.rglob("*")
                   if p.is_file() and not SKIP & set(p.parts) and not p.name.endswith((".pyc", ".fetch")))
    h = hashlib.sha256()
    for p in files:
        h.update(p.relative_to(folder).as_posix().encode() + b"\0" + hashlib.sha256(p.read_bytes()).digest())
    digest = h.hexdigest()
    if info.exists() and zpath.exists() and digest in info.read_text():
        return 0
    zpath.parent.mkdir(parents=True, exist_ok=True)
    stamp = time.localtime()[:6]
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in files:
            entry = zipfile.ZipInfo(f"{zpath.stem}/{p.relative_to(folder).as_posix()}", stamp)
            entry.external_attr = (0o755 if p.suffix in (".py", ".sh", ".command") else 0o644) << 16
            entry.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(entry, p.read_bytes())
    m = None   # the first "Draft N" in the folder's status page or README
    for name in ("KIT-STATUS.md", "STATUS.md", "README.md"):
        f = folder / name
        m = re.search(r"\bDraft\s+\d+(?:\.\d+)*", f.read_text()) if f.exists() else None
        if m:
            break
    size = zpath.stat().st_size
    meta = {"status": m.group(0) if m else "", "updated": time.strftime("%-d %B %Y"), "files": len(files),
            "size": f"{size / 1e6:.1f} MB" if size >= 1e6 else f"{size // 1000} KB", "contents": digest}
    info.parent.mkdir(parents=True, exist_ok=True)
    info.write_text(f"window.{var} = " + json.dumps(meta, indent=1) + ";\n")
    print(f"{zpath.name} rebuilt: {len(files)} files, {meta['size']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
