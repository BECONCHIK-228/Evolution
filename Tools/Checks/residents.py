"""Validate the offline roster. Visual sign-off is still required."""
from pathlib import Path
import csv
import hashlib

ROOT = Path(__file__).resolve().parents[2]


def check(rows, assets):
    seen = {}
    for row in rows:
        prefab = assets / row["prefab"]
        mesh = assets / row["fbx"]
        if not prefab.name.startswith(row["id"] + "-") or not prefab.is_file():
            raise ValueError(f"Invalid prefab for {row['id']}")
        keys = {key: row[key].strip().casefold() for key in ("id", "face", "silhouette", "prefab", "fbx")}
        keys["geometry"] = hashlib.sha256(mesh.read_bytes()).hexdigest()
        for key, value in keys.items():
            if not value or (key, value) in seen:
                raise ValueError(f"{row['id']}: empty or duplicate {key} ({value})")
            seen[key, value] = row["id"]
    if not rows or {a.relative_to(assets).as_posix() for a in assets.rglob("*.prefab")} != {r["prefab"] for r in rows}:
        raise ValueError("Missing or unregistered resident")


if __name__ == "__main__":
    with (ROOT / "Docs/Residents/roster.csv").open(encoding="utf-8") as roster:
        residents = list(csv.DictReader(roster))
    check(residents, ROOT / "Game/Assets/Residents")
    print(f"OK: {len(residents)} residents")
