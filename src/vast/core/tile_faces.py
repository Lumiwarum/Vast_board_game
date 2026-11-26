"""Physical tile identities and clockwise rotations in the user-selected sheet."""

import json
from dataclasses import dataclass
from importlib.resources import files

from .state import Tile

EDGES = "NESW"


@dataclass(frozen=True)
class Face:
    id: str
    face: str
    walls: str
    back: str


CATALOG = tuple(
    Face(**item)
    for item in json.loads(
        files("vast").joinpath("packs/base/tile_faces.json").read_text(encoding="utf-8")
    )["tiles"]
)
BY_ID = {face.id: face for face in CATALOG}
WORKSHOP_ARMORIES = tuple(json.loads(
    files("vast").joinpath("packs/base/workshop_tiles.json").read_text(encoding="utf-8")
)["armories"])


def rotated(walls: str, degrees: int) -> str:
    if degrees not in (0, 90, 180, 270):
        raise ValueError("Expected a quarter-turn")
    edges = {EDGES[(EDGES.index(edge) + degrees // 90) % 4] for edge in walls}
    return "".join(edge for edge in EDGES if edge in edges)


def public_art(tile: Tile) -> dict:
    if not tile.lit:
        name = "armory" if tile.face == "Armory" else "dark"
        return {"art": f"sheet-back-{name}.png", "art_rotation": 0}
    if tile.face == "Entrance":
        return {"art": "tile-entrance.png", "art_rotation": tile.rotation}
    if tile.tile_id is None:
        raise ValueError(f"Unbound lit tile: {tile.face}")
    return {"art": tile.tile_id + ".png", "art_rotation": tile.art_rotation}


def assign_practice_faces(tiles) -> None:
    used = set()
    for tile in tiles.values():
        if not tile.lit or tile.face == "Entrance":
            continue
        candidates = (
            (face, angle)
            for face in CATALOG
            if face.id not in used and face.face == tile.face
            for angle in (0, 90, 180, 270)
            if rotated(face.walls, angle) == tile.walls
        )
        selected = next(candidates, None)
        if selected is None:
            raise ValueError(f"Unavailable tile in practice setup: {tile}")
        face, tile.art_rotation = selected
        tile.tile_id = face.id
        used.add(face.id)
