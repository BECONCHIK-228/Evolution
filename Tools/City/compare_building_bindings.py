#!/usr/bin/env python3
"""Compare Unity ManualEdits buildings by ID without writing files or invoking Git."""
import argparse
import hashlib
import json
import re
import sys


def require(ok, message):
    if not ok:
        raise ValueError(message)


def record(lines, start, result):
    fields = {}
    for i, line in enumerate(lines):
        match = re.fullmatch(rb"(?:  - |    )(id|model|deleted):[ ]*(.*)", line.rstrip(b"\r\n"))
        if match and (i == 0 or line.startswith(b"    ")):
            key, value = match.groups()
            require(key not in fields, f"line {start+i}: duplicate field")
            fields[key] = value.strip()
    ident = fields.get(b"id", b"")
    if len(ident) >= 2 and ident[:1] == ident[-1:] and ident[:1] in (b"'", b'"'):
        ident = ident[1:-1]
    require(re.fullmatch(rb"-?[0-9]+|manual-[a-fA-F0-9]{32}", ident),
            f"line {start}: missing or invalid ID")
    key = ident.decode("ascii")
    require(key not in result, f"line {start}: duplicate ID {key}")
    model = re.fullmatch(rb"\{fileID: *(-?[0-9]+)(?:, *guid: *([a-fA-F0-9]{32}), *type: *[0-9]+)?\}",
                         fields.get(b"model", b""))
    require(model, f"line {start}: missing or invalid model")
    deleted = fields.get(b"deleted", b"0")
    require(deleted in (b"0", b"1"), f"line {start}: invalid deleted")
    result[key] = dict(fileID=model[1].decode("ascii"),
                       guid=model[2].decode("ascii").lower() if model[2] else None,
                       deleted=deleted == b"1", sha256=hashlib.sha256(b"".join(lines)).hexdigest())


def read(path):
    result = {}
    found = active = empty = False
    lines = []
    with open(path, "rb") as stream:
        for n, line in enumerate(stream, 1):
            if line.startswith(b"  buildings:"):
                require(not found, f"line {n}: duplicate buildings")
                value = line.split(b":", 1)[1].strip()
                require(value in (b"", b"[]"), f"line {n}: unsupported buildings")
                found = active = True
                empty = value == b"[]"
                continue
            if not active:
                continue
            if line.startswith(b"  - "):
                require(not empty, f"line {n}: item after []")
                if lines:
                    record(lines, start, result)
                start, lines = n, [line]
            elif re.match(rb"  [A-Za-z_][A-Za-z_0-9]*:|--- ", line):
                active = False
            elif lines and (line.startswith(b"    ") or not line.strip()):
                lines.append(line)
            elif line.strip():
                raise ValueError(f"line {n}: unexpected buildings layout")
    require(found, "missing buildings section")
    if lines:
        record(lines, start, result)
    require(empty or result, "empty buildings must use []")
    return result


def change(base, side):
    if side == base:
        return "unchanged"
    if side is None:
        return "removed"
    if side["deleted"] and (base is None or not base["deleted"]):
        return "marked_deleted"
    return "added" if base is None else "modified"


def compare(ours, theirs, base=None):
    same, changes, review = [], {}, []
    for key in sorted(ours.keys() | theirs.keys() | (base or {}).keys()):
        a, b = ours.get(key), theirs.get(key)
        old = base.get(key) if base is not None else None
        if a == b and (base is None or a == old):
            same.append(key)
            continue
        row = dict(ours=a, theirs=b)
        if base is None:
            status = "only_theirs" if a is None else "only_ours" if b is None else "different"
            if a and b:
                review.append(key)
        else:
            row.update(base=old, ours_change=change(old, a), theirs_change=change(old, b))
            status = "both_same" if a == b else "theirs" if a == old else "ours" if b == old else "conflict"
            if status == "conflict":
                review.append(key)
        if a and b:
            row["same_model"] = (a["guid"], a["fileID"]) == (b["guid"], b["fileID"])
        row["status"] = status
        changes[key] = row
    return dict(mode="two" if base is None else "three", identical=same, changes=changes, review=review)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", nargs="?")
    parser.add_argument("ours")
    parser.add_argument("theirs")
    args = parser.parse_args()
    inputs = {}
    for role, path in vars(args).items():
        if path is None:
            continue
        try:
            inputs[role] = read(path)
        except (OSError, ValueError) as exc:
            message = exc.strerror if isinstance(exc, OSError) else str(exc)
            print(json.dumps(dict(input=role, error=message)), file=sys.stderr)
            return 2
    report = compare(**inputs)
    print(json.dumps(report, separators=(",", ":")))
    return int(bool(report["review"]))


if __name__ == "__main__":
    sys.exit(main())
