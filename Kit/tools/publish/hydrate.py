#!/usr/bin/env python3
"""Makes sure a OneDrive file is fully downloaded to this Mac, then exits 0.

Background jobs started by launchd are not allowed to trigger OneDrive downloads by default (reading a cloud-only
file fails with "Resource deadlock avoided"). This turns that permission on for this process only, then reads the file.
Usage: hydrate.py FILE [SECONDS]   (SECONDS = how long to wait for the download, default 600)
"""
import ctypes
import ctypes.util
import signal
import sys
import time

IOPOL_TYPE_VFS_MATERIALIZE_DATALESS_FILES = 3
IOPOL_SCOPE_PROCESS = 0
IOPOL_MATERIALIZE_DATALESS_FILES_ON = 2


def allow_downloads():
    libc = ctypes.CDLL(ctypes.util.find_library("c"), use_errno=True)
    if libc.setiopolicy_np(IOPOL_TYPE_VFS_MATERIALIZE_DATALESS_FILES, IOPOL_SCOPE_PROCESS, IOPOL_MATERIALIZE_DATALESS_FILES_ON) != 0:
        print(f"could not enable downloads for this process (errno {ctypes.get_errno()})", file=sys.stderr)


def main():
    path = sys.argv[1]
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 600
    allow_downloads()
    signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError(f"no data after {limit}s")))
    signal.alarm(limit)
    start, size = time.time(), 0
    try:
        with open(path, "rb") as f:
            while True:
                chunk = f.read(1 << 20)
                if not chunk:
                    break
                size += len(chunk)
    except Exception as e:  # report and let the caller skip this run
        print(f"{type(e).__name__}: {e}", file=sys.stderr)
        return 1
    print(f"read {size} bytes in {time.time() - start:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
