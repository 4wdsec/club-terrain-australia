#!/usr/bin/env python3
"""Download and verify the Australian terrain archives (about 5 GB).

The three Australian data downloaders can share one folder.
Run this script again in the same folder to resume the pinned release.
See https://github.com/4wdsec/club-terrain-australia for data credits and usage.
"""

import argparse
import hashlib
import json
import re
from pathlib import Path
from urllib.request import urlopen

BASE = "https://github.com/4wdsec/club-terrain-australia/releases"


def fetch(tag, name, size, digest):
    print("Downloading", name, flush=True)
    with urlopen(f"{BASE}/download/{tag}/{name}", timeout=120) as response:
        data = response.read(size + 1)
    if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Size or SHA-256 mismatch for {name}")
    return data


def main():
    manifest = Path("terrain.json")
    if not manifest.exists():
        with urlopen(f"{BASE}/latest/download/{manifest}", timeout=60) as response:
            raw = response.read()
        json.loads(raw)
        manifest.write_bytes(raw)

    m = json.loads(manifest.read_bytes())
    tag = m["release"]
    if m["schema"] != 2 or not re.fullmatch(r"terrain-au-[0-9]{14}", tag):
        raise ValueError("Unexpected release or manifest schema")
    folder = Path(tag)
    folder.mkdir(exist_ok=True)

    chunk = 8 * 1024 * 1024
    files = [("relief.pmtiles", m["relief_bytes"]),
             ("contours.pmtiles", m["bytes"] - m["relief_bytes"])]
    digests = m["sha256"]
    if sum((size + chunk - 1) // chunk for _, size in files) != len(digests):
        raise ValueError("Unexpected part count")

    i = 0
    for name, size in files:
        target = folder / name
        partial = folder / (name + ".partial")
        complete = target.exists()
        path = target if complete else partial
        with path.open("rb" if complete else "a+b") as out:
            for offset in range(0, size, chunk):
                n = min(chunk, size - offset)
                out.seek(offset)
                data = out.read(n)
                if len(data) != n or hashlib.sha256(data).hexdigest() != digests[i]:
                    if complete:
                        raise ValueError(f"Existing file failed verification: {path}")
                    data = fetch(tag, f"terrain-{i:04d}.part", n, digests[i])
                    out.truncate(offset)
                    out.seek(offset)
                    out.write(data)
                i += 1
        if path.stat().st_size != size:
            raise ValueError(f"Final verification failed for {path}")
        if not complete:
            partial.rename(target)
        print("Verified", target)


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    try:
        main()
    except KeyboardInterrupt:
        raise SystemExit("Stopped. Run again in this folder to resume.") from None
    except (OSError, ValueError, KeyError) as error:
        raise SystemExit(f"Download stopped: {error}") from None
