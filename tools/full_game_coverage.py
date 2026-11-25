"""Maintain the full-game coverage ledger. Run from any working directory."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "docs/rules/full_game.csv"
FIELDS = ["role", "group", "action", "status", "retail_source", "pytest_node"]
ROLES = ("paladin", "skeletons", "spider", "manor", "warlock")


def catalog_keys():
    for role in ROLES:
        path = ROOT / f"src/vast/packs/base/{role}_actions.json"
        for entry in json.loads(path.read_text(encoding="utf-8-sig")):
            yield role, entry["group"], entry["name"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sync", action="store_true", help="append missing catalog rows")
    args = parser.parse_args()
    rows = []
    if LEDGER.exists():
        with LEDGER.open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            if reader.fieldnames != FIELDS:
                raise SystemExit("Unexpected ledger header")
            rows = list(reader)
    keys = [tuple(row[field] for field in FIELDS[:3]) for row in rows]
    if len(set(keys)) != len(keys):
        raise SystemExit("Duplicate ledger key")
    missing = sorted(set(catalog_keys()) - set(keys))
    if missing and not args.sync:
        raise SystemExit(f"{len(missing)} catalog entries missing. Run with --sync.")
    for key in missing:
        rows.append(dict(zip(FIELDS, (*key, "unaudited", "", ""), strict=True)))
    for row in rows:
        if row["status"] not in {"unaudited", "specified", "implemented", "verified"}:
            raise SystemExit(f"Invalid status: {row}")
        if row["status"] != "unaudited" and not row["retail_source"].strip():
            raise SystemExit(f"Missing retail citation: {row}")
        if row["status"] == "verified":
            path, sep, name = row["pytest_node"].partition("::")
            if not sep or not name or not (ROOT / path).is_file():
                raise SystemExit(f"Missing pytest node: {row}")
    if missing:
        with LEDGER.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)
    for role in sorted({row["role"] for row in rows}):
        print(role, dict(Counter(row["status"] for row in rows if row["role"] == role)))


if __name__ == "__main__":
    main()
