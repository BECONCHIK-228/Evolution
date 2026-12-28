#!/usr/bin/env python3
"""Refresh the authored bridge module's source-derived data tables; no Unity/network required."""
import argparse
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[3]
DEFAULT_TARGET = PROJECT / "Game/Assets/Scripts/CityRoute10Bridges.cs"

def edit_one(source, pattern, replacement):
    new, count = re.subn(pattern, lambda match: match.group(1) + replacement + match.group(2),
                         source, flags=re.DOTALL)
    if count != 1:
        raise ValueError(f"Expected exactly one native table matching {pattern!r}, found {count}.")
    return new

def generate(source, data):
    for label, way in data["axis_ways"].items():
        pts = way["xz"]
        if not len(pts) >= 2 or any(q[1] <= p[1] for p, q in zip(pts, pts[1:])):
            raise ValueError(f"Invalid northing axis for OSM way {way['osm_way']}.")
        rows = "".join(f"            new({x:.4f}f, {z:.4f}f),\n" for x, z in pts)
        source = edit_one(source, rf"(static readonly Vector2\[\] R10{re.escape(label)} = \{{\n).*?(        \}};)", rows)
    ids = ",".join(str(way) for way in data["core_way_ids"])
    source = edit_one(source, r"(HashSet<long> R10Core = new\(\) \{ ).*?( \};)", ids)
    rows = []
    for way, pts in data["approach_way_xzh"].items():
        vec = ",".join(f"new({x:.4f}f,{h:.4f}f,{z:.4f}f)" for x, z, h in pts)
        rows.append("            {"+way+",new Vector3[]{"+vec+"}},\n")
    return edit_one(source, r"(Dictionary<long,Vector3\[\]> R10Elevated = new\(\)\{\n).*?(        \};)", "".join(rows))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=Path, default=DEFAULT_TARGET)
    parser.add_argument("--check", action="store_true", help="report stale source data without modifying files")
    args = parser.parse_args()
    source = args.target.read_text(encoding="utf-8")
    data = json.loads((HERE / "bridge_geometry.json").read_text(encoding="utf-8"))
    refreshed = generate(source, data)
    if refreshed != source:
        if args.check:
            raise SystemExit("Bridge geometry tables are stale; run generate.py.")
        args.target.write_text(refreshed, encoding="utf-8")
    print(f"Bridge tables OK: {len(data['axis_ways'])} rail axes, "
          f"{len(data['core_way_ids'])} road/footway grade IDs, {len(data['approach_way_xzh'])} approach profiles.")
if __name__ == "__main__":
    main()
