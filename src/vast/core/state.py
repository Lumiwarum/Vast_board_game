from dataclasses import dataclass, field
from typing import Literal

Point = tuple[int, int]
EDGES: dict[str, Point] = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}
OPPOSITE = {"N": "S", "E": "W", "S": "N", "W": "E"}


def at(point: Point, edge: str) -> Point:
    dx, dy = EDGES[edge]
    return point[0] + dx, point[1] + dy


@dataclass(frozen=True)
class Config:
    pack: str = "base"
    scenario: str = "first-crusade"


@dataclass
class Tile:
    face: str
    lit: bool
    walls: str = ""
    rotation: int = 0
    tile_id: str | None = None
    art_rotation: int = 0


@dataclass(frozen=True)
class Action:
    type: str
    value: str = ""


@dataclass(frozen=True)
class Event:
    kind: str
    text: str


@dataclass
class State:
    seed: int
    tiles: dict[Point, Tile]
    position: Point
    phase: Literal["approach", "orient", "combat", "complete"] = "approach"
    cubes: int = 3
    strength: int = 0
    grit: int = 0
    light: int = 0
    fury: int = 0
    ghost: bool = False
    events: list[Event] = field(default_factory=list)
    history: list[Action] = field(default_factory=list)
