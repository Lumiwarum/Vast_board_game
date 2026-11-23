"""Extract local demo illustrations from the November 2019 rulebook."""

import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import pymupdf
from PIL import Image

CACHE = Path(__file__).resolve().parents[2] / "assets" / "private"
EDITION = "f4bd943421017a1a5cff9bd6c4c37b1cedcec4820ac66ec4045b6ca95f920389"
# PDF image object IDs and rotation in degrees counterclockwise, as printed.
IMAGES = (
    ("board.png", 1763, 180, 803),
    ("tile-armory-dark.png", 1158, 0, 92),
    ("tile-starting-pit.png", 1256, 0, 91),
    ("tile-dark.png", 2459, 0, 440),
    ("tile-entrance.png", 2489, -90, 440),
    ("tile-poltergeist.png", 2474, 90, 440),
    ("cover.jpg", 10162, 0, 860),
)


def extract(pdf: Path) -> None:
    if sha256(pdf.read_bytes()).hexdigest() != EDITION:
        raise ValueError("This extractor requires the November 2019 rulebook edition.")
    CACHE.mkdir(parents=True, exist_ok=True)
    with pymupdf.open(pdf) as document:
        for name, ref, angle, size in IMAGES:
            embedded = document.extract_image(ref)
            with Image.open(BytesIO(embedded["image"])) as source:
                face = source.convert("RGB").rotate(angle, expand=True)
                face.thumbnail((size, size))
                face.save(CACHE / name)
        color = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.Pixmap(document, 2580))
        mask = pymupdf.Pixmap(document, 2579)
        pymupdf.Pixmap(color, mask).save(CACHE / "enemy-poltergeist.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rulebook", type=Path)
    extract(parser.parse_args().rulebook)
