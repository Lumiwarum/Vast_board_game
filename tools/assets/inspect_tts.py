"""Inspect a local TTS JSON as data and list deck layouts and asset references."""

import argparse
import json
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit


def inspect(document: dict[str, Any]) -> dict[str, list[Any]]:
    decks = []
    references: set[str] = set()
    pending: list[Any] = [document]
    while pending:
        node = pending.pop()
        if isinstance(node, list):
            pending.extend(node)
            continue
        if not isinstance(node, dict):
            continue
        for key, value in node.items():
            if isinstance(value, (dict, list)):
                pending.append(value)
            elif (
                key.lower().endswith("url")
                and isinstance(value, str)
                and urlsplit(value).scheme in {"https", "http"}
            ):
                references.add(value)
        for identifier, deck in node.get("CustomDeck", {}).items():
            decks.append(
                {
                    "deck": identifier,
                    "object": node.get("GUID"),
                    "columns": deck.get("NumWidth"),
                    "rows": deck.get("NumHeight"),
                    "faces": deck.get("FaceURL"),
                    "back": deck.get("BackURL"),
                    "card_ids": node.get("DeckIDs", []),
                    "card_id": node.get("CardID"),
                }
            )
    return {"decks": decks, "references": sorted(references)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("save", type=Path)
    result = inspect(json.loads(parser.parse_args().save.read_text(encoding="utf-8-sig")))
    print(json.dumps(result, indent=2))
