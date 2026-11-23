"""Fetch the public Living Rules illustrations into the private local asset cache."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

BASE = "https://vast.mm.livingrules.io/assets/image/"
CACHE = Path(__file__).resolve().parents[2] / "assets" / "private"
FILES = {
    "header.jpg": "header.jpg",
    "paladin.png": "Paladin_Figure.png",
    "skeletons.png": "skeletons_scale.png",
    "spider.png": "spider_group_shot.png",
    "manor.png": "wraith_2.png",
    "warlock.png": "enchanter_concept001.png",
    "blood.png": "5_icon_blood.png",
    "treasure.png": "5_icon_chest.png",
    "poltergeist.png": "5_icon_geist.png",
    "pit.png": "5_icon_pit.png",
    "armory.png": "5_icon_armory.png",
    "shrine.png": "5_icon_shrine.png",
    "map-reference.png": "4_map.png",
    "tile-reference.png": "4_tiles.png",
}


def fetch(item: tuple[str, str]) -> str:
    local, remote = item
    with urlopen(BASE + remote, timeout=40) as response:
        data = response.read()
    signature = b"\x89PNG\r\n\x1a\n" if local.endswith(".png") else b"\xff\xd8\xff"
    if not data.startswith(signature):
        raise ValueError(f"Unexpected image format for {remote}")
    with NamedTemporaryFile(dir=CACHE, delete=False) as output:
        output.write(data)
    Path(output.name).replace(CACHE / local)
    return local


if __name__ == "__main__":
    CACHE.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        for name in pool.map(fetch, FILES.items()):
            print(name)
