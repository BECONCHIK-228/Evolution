#!/usr/bin/env python3
"""Read-only city-build receipt/payload and working tree check. Python 3.9+."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import unicodedata


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def target_key(name):
    require(isinstance(name, str) and name, "invalid target")
    key = unicodedata.normalize("NFC", name).casefold()
    for part in key.split("/"):
        require(part and not part.startswith(".") and not part.endswith((" ", "."))
                and not re.search(r'[\x00-\x1f<>:"\\|?*]', part)
                and not re.fullmatch(r"(con|prn|aux|nul|com[1-9]|lpt[1-9])", part.split(".")[0])
                and part not in {"work", "library", "cache", "caches", "__pycache__", "temp",
                                 "obj", "logs", "usersettings", "node_modules", "id_rsa", "id_ed25519",
                                 "id_dsa", "id_ecdsa", "keys", "keystore", "packagecache", "shadercache"}
                and not re.search(r"(^|[._-])(secrets?|credentials?|passwords?|tokens?|private[_-]?keys?|api[_-]?keys?|access[_-]?keys?)([._-]|$)", part)
                and not part.endswith((".key", ".pem", ".pfx", ".p12", ".keystore", ".jks", ".env")),
                f"unsafe target {name!r}")
    return key


def mode(path):
    s = path.lstat()
    require(not stat.S_ISLNK(s.st_mode) and not getattr(s, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
            f"symlink/reparse point {path}")
    return s.st_mode


def directory(path):
    require(".." not in path.parts, f"use a direct root path: {path}")
    path = path.absolute()
    for p in (*reversed(path.parents), path):
        require(stat.S_ISDIR(mode(p)), f"not a directory: {p}")
    return path


def inventory(folder, prefix=""):
    for path in folder.iterdir():
        name = prefix + path.name
        target_key(name)
        m = mode(path)
        if stat.S_ISDIR(m):
            yield from inventory(path, name + "/")
        else:
            require(stat.S_ISREG(m), f"non-file {name}")
            yield unicodedata.normalize("NFC", name)


def fingerprint(root, name):
    path = root
    for part in name.split("/"):
        path /= part
        try:
            m = mode(path)
        except FileNotFoundError:
            return None, None
        if path != root / name:
            require(stat.S_ISDIR(m), f"invalid parent {path}")
    require(stat.S_ISREG(m), f"not a regular file {path}")
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            size += len(chunk)
            digest.update(chunk)
    return digest.hexdigest(), size


def head(repo):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    out = subprocess.check_output(
        ["git", "--no-optional-locks", "-C", str(repo), "rev-parse",
         "--show-toplevel", "--verify", "HEAD^{commit}"], text=True, env=env)
    top, commit = out.splitlines()
    require(repo.samefile(top), "repo must be the checkout root")
    return commit


def number(n):
    return type(n) is int and n >= 0


def sha(s):
    return isinstance(s, str) and re.fullmatch("[0-9a-f]{64}", s)


def verify(args):
    pack, repo = directory(args.package), directory(args.repo)
    require({p.name for p in pack.iterdir()} == {"receipt.json", "payload"},
            "expected only receipt.json and payload/")
    receipt = pack / "receipt.json"
    require(stat.S_ISREG(mode(receipt)), "invalid receipt")
    payload = directory(pack / "payload")
    raw = receipt.read_bytes()
    tag = hashlib.sha256(raw).hexdigest()
    require(args.receipt_sha is None or tag == args.receipt_sha, "receipt SHA mismatch")
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    require(isinstance(data, dict), "invalid receipt")
    rows = data["files"]
    require(isinstance(rows, list) and rows and number(data["count"]) and data["count"] == len(rows),
            "invalid files/count")
    names = set()
    for row in rows:
        require(isinstance(row, dict), "invalid row")
        name = row["target"]
        key = target_key(name)
        require(key not in names, f"duplicate target {name}")
        names.add(key)
        require(number(row["size"]) and sha(row["sha"]) and
                (row["before"] is None or sha(row["before"])) and
                isinstance(row["kind"], str) and row["kind"].strip(), f"bad metadata {name}")
    total = sum(row["size"] for row in rows)
    require(number(data["bytes"]) and data["bytes"] == total, "invalid bytes")
    actual = list(inventory(payload))
    expected = {unicodedata.normalize("NFC", r["target"]) for r in rows}
    require(len(actual) == len(set(actual)), "duplicate payload paths")
    extra = sorted(set(actual) - expected)
    missing = sorted(expected - set(actual))
    require(not extra and not missing, f"payload extra={extra[:3]} missing={missing[:3]}")
    commit = head(repo)
    require(data["base"] == commit, f"HEAD mismatch: {commit}")
    errors = []
    for row in rows:
        name = row["target"]
        after = row["sha"], row["size"]
        if fingerprint(payload, name) != after:
            errors.append(f"payload SHA/size: {name}")
        current = fingerprint(repo, name)
        if args.mode == "before" and current[0] != row["before"]:
            errors.append(f"before mismatch: {name}")
        if args.mode == "installed" and current != after:
            errors.append(f"installed SHA/size: {name}")
    require(not errors, f"{len(errors)} mismatches\n" + "\n".join(errors[:8]))
    print(f"OK {args.mode} files={len(rows)} bytes={total} HEAD={commit[:12]} receipt={tag}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["before", "installed"])
    parser.add_argument("package", type=Path)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--receipt-sha", help="trusted SHA-256 of receipt.json")
    try:
        verify(parser.parse_args())
    except (ValueError, KeyError, OSError, subprocess.SubprocessError, RecursionError) as exc:
        print(f"FAIL {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
