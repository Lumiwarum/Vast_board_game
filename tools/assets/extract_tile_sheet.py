"""Crop the user-supplied TMM Tiles PDF and record its printed edges, in page orientation."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from statistics import median

import pymupdf
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
SOURCE = "https://drive.google.com/file/d/19KFib3UlznH9JZdhr1CsrbgK5-4bKKMQ/view"
DIGEST = "9f6b074d5058105c87fdb68e24e58b03073dcb96111197111b34167ff1805e7b"
# Row-major order on front pages; the spiral symbol occupies the Blood category.
FACES = {
    1: ["Starting pit"] + ["Armory"] * 5 + ["Pit"] * 9,
    3: ["Pit"] * 3 + ["Blood"] * 8 + ["Treasure"] * 2 + ["Blood"] * 2,
    5: ["Blood"] + ["Treasure"] * 2 + ["Blood"] + ["Treasure"] * 2 + ["Poltergeist"] * 9,
    7: ["Shrine"] * 6,
}


def crop_page(page):
    boxes = [b["bbox"] for b in page.get_image_info() if b["width"] == 675]
    # Ignore the extra symbol overlaid on the first tile when locating the grid.
    # Render the complete page so that overlay is retained in the finished crop.
    boxes.sort(key=lambda r: (round(r[1] / 143), r[0]))
    scale = 675 / 143
    pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale))
    image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    return [
        image.transform(
            (675, 675),
            Image.Transform.EXTENT,
            tuple(c * scale for c in box),
            Image.Resampling.BICUBIC,
        )
        for box in boxes
    ]


def printed_walls(image):
    mask = ""
    for turns, edge in enumerate("NESW"):
        upright = image.rotate(90 * turns).convert("L")
        middle = upright.crop((245, 15, 430, 32))
        level = median(middle.tobytes())
        if 50 <= level <= 100:
            raise ValueError(f"Ambiguous {edge} edge. Review the original sheet.")
        if level < 50:
            mask += edge
    return mask


def extract(pdf):
    if hashlib.sha256(pdf.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Expected TMM Tiles.pdf from the supplied Drive folder.")
    cache = ROOT / "assets/private"
    cache.mkdir(exist_ok=True, parents=True)
    entries = []
    overview = Image.new("RGB", (6 * 150, 9 * 170), "#f9f7f1")
    draw = ImageDraw.Draw(overview)
    with pymupdf.open(pdf) as doc:
        for page, names in FACES.items():
            images = crop_page(doc[page - 1])
            backs = crop_page(doc[page])
            for index, (name, image) in enumerate(zip(names, images, strict=True)):
                tile_id = f"sheet-{page}-{index + 1:02d}"
                row, col = divmod(index, 3)
                back = backs[3 * row + 2 - col]
                # Backs are mirrored across the three-column duplex sheet.
                back_id = "sheet-back-" + (
                    "armory" if name == "Armory" else "pit" if name == "Starting pit" else "dark"
                )
                if not any(t["back"] == back_id for t in entries):
                    back.save(cache / (back_id + ".png"))
                mask = printed_walls(image)
                n = len(entries)
                image.save(cache / (tile_id + ".png"))
                x = n % 6 * 150
                y = n // 6 * 170
                overview.paste(image.resize((138, 138), Image.Resampling.LANCZOS), (x + 6, y + 2))
                draw.text((x + 6, y + 141), f"{page}.{index + 1} {name}", fill="black")
                draw.text((x + 6, y + 154), "Walls " + (mask or "none"), fill="black")
                entries.append({"id": tile_id, "face": name, "walls": mask, "back": back_id})
    expected = {
        "Blood": 12,
        "Pit": 12,
        "Poltergeist": 9,
        "Treasure": 6,
        "Shrine": 6,
        "Armory": 5,
        "Starting pit": 1,
    }
    if Counter(e["face"] for e in entries) != expected:
        raise ValueError("Unexpected tile distribution")
    overview.save(cache / "tile-sheet-gallery.jpg", quality=92)
    manifest = {
        "source": SOURCE,
        "sha256": DIGEST,
        "edition": "User-selected TMM Tiles.pdf, PNP - Public",
        "orientation": "Clockwise from PDF upright. Walls listed north, east, south, west.",
        "tiles": entries,
    }
    (ROOT / "src/vast/packs/base/tile_faces.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    extract(parser.parse_args().pdf)
