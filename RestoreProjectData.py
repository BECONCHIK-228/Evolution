"""Restore the original large Unity resources from the checked-in gzip parts."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import tempfile

root = Path(__file__).resolve().parent
for item in json.loads((root / "ProjectData/manifest.json").read_text(encoding="utf-8")):
    target = root / item["path"]
    if target.exists():
        digest = hashlib.sha256()
        with target.open("rb") as source:
            for chunk in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(chunk)
        if digest.hexdigest() != item["sha256"]:
            raise SystemExit(f"Existing file differs, refusing to overwrite: {target}")
        print(f"Already present: {target}")
        continue
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=target.parent)
    try:
        digest = hashlib.sha256()
        size = 0
        with os.fdopen(fd, "wb") as output:
            decompressor = __import__("zlib").decompressobj(16 + __import__("zlib").MAX_WBITS)
            for part in sorted((root / item["parts"]).glob("*.part")):
                chunk = decompressor.decompress(part.read_bytes())
                output.write(chunk)
                digest.update(chunk)
                size += len(chunk)
            tail = decompressor.flush()
            output.write(tail)
            digest.update(tail)
            size += len(tail)
        if not decompressor.eof or size != item["size"] or digest.hexdigest() != item["sha256"]:
            raise ValueError(f"Integrity check failed: {target}")
        os.replace(temporary, target)
        print(f"Restored: {target}")
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
