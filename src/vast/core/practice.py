"""Automatically adjudicated practice positions for the five base roles.

Each fixture is a late-turn decision with a documented stopping point.
No manual state mutation is exposed to the player.
"""

import json
from collections import Counter, deque
from copy import deepcopy
from dataclasses import dataclass, field
from functools import cache
from importlib.resources import files

from .engine import can_enter
from .state import EDGES, OPPOSITE, Action, Point, Tile, at

COLUMNS = "ABCDEFG"
ALL_SPACES = tuple((x, y) for y in range(7) for x in range(7))
TITLES = {
    "paladin": "The shrine passage",
    "skeletons": "A Skeleton at the Armory",
    "spider": "Feed and frighten",
    "manor": "Walls and the Wraith",
    "warlock": "The curse network",
}
BRIEFS = {
    "paladin": "One hero cube remains. Choose your action on the lit corridor. This position ends before turn cleanup.",
    "skeletons": "Casty has finished moving. Resolve her ability and one optional March Order action, then stop before the next activation.",
    "spider": "Resolve the Gain Terror phase with six webs on the map. Choose the order of Feed and Scare, or finish early.",
    "manor": "One cube is assigned to Walls and one to Move Wraith. Resolve those powers in order. This position stops before the ritual phase.",
    "warlock": "Spend your last magic cube. The Warlock has no learned spells in this position.",
}


@cache
def profile(filename: str) -> dict:
    return json.loads(
        files("vast").joinpath("packs/base", filename).read_text(encoding="utf-8-sig")
    )


def update_dial(s: "Position") -> None:
    dial = profile("spider_profile.json")["terror_dial"]
    row = dial["rows"][s.stats["Terror"]]
    s.stats.update(Defense=row["defense"], Spirit=row["spirit"])


def address(p: Point) -> str:
    return COLUMNS[p[0]] + str(p[1] + 1)


def point(value: str) -> Point:
    return COLUMNS.index(value[0]), int(value[1]) - 1


def surrounding(p: Point, q: Point) -> bool:
    return max(abs(p[0] - q[0]), abs(p[1] - q[1])) == 1


def distance(p: Point, q: Point) -> int:
    return abs(p[0] - q[0]) + abs(p[1] - q[1])


@dataclass
class Position:
    role: str
    phase: str
    tiles: dict[Point, Tile]
    figures: dict[str, Point]
    stats: dict[str, int]
    tokens: dict[Point, Counter] = field(default_factory=dict)
    forces: set[tuple[Point, Point]] = field(default_factory=set)
    hand: list[str] = field(default_factory=list)
    used: set[str] = field(default_factory=set)
    log: list[str] = field(default_factory=list)


def fixture(role: str) -> Position:
    if role not in TITLES:
        raise ValueError("Unknown faction")
    tiles = {
        (2, 3): Tile("Shrine", True),
        (3, 3): Tile("Pit", True),
        (4, 3): Tile("Shrine", True),
        (3, 2): Tile("Dark", False),
        (3, 4): Tile("Blood", True),
        (4, 4): Tile("Dark", False),
        (2, 4): Tile("Poltergeist", True, "NS"),
        (2, 2): Tile("Dark", False),
    }
    if role == "paladin":
        # A cleared corridor isolates Sprint, Crusade, shrine use and ordinary combat.
        tiles = {p: t for p, t in tiles.items() if t.lit}
        tiles[4, 3] = Tile("Blood", True)
        return Position(
            role,
            "choose",
            tiles,
            {"Paladin": (3, 3), "Poltergeist": (4, 3)},
            {"Hero cubes": 1, "Strength": 2, "Defense": 2, "Grit": 0, "Light": 0, "Fury": 0},
        )
    if role == "skeletons":
        tiles[4, 3] = Tile("Armory", False)
        tiles[4, 4] = Tile("Entrance", True, "N")
        return Position(
            role,
            "activate",
            tiles,
            {"Casty": (4, 3)},
            {"Stability": 2},
            {(4, 3): Counter(Treasure=1)},
        )
    if role == "spider":
        state = Position(
            role,
            "terror",
            tiles,
            {"Giant Spider": (3, 3)},
            {"Blood": 3, "Terror": 3},
            {(2, 3): Counter(Web=3), (4, 3): Counter(Web=3)},
            hand=["Eyes", "Fangs", "Webs"],
        )
        update_dial(state)
        return state
    if role == "manor":
        tracks = profile("board_geometry.json")["manor_tracks"]
        return Position(
            role,
            "walls",
            tiles,
            {"Wraith": (3, 3)},
            {"Wall allowance": tracks["walls"][1], "Moves left": tracks["wraith"][1]},
        )
    return Position(
        role,
        "choose",
        tiles,
        {
            "Warlock": (3, 3),
            "Paladin": (2, 3),
            "Poltergeist 1": (2, 2),
            "Poltergeist 2": (4, 4),
            "Casty": (4, 3),
        },
        {"Magic cubes": 1, "Curses": 0},
        {(3, 2): Counter(Treasure=1)},
    )


def boundary(p: Point, q: Point) -> tuple[Point, Point]:
    return (p, q) if p < q else (q, p)


def reachable(s: Position, origin: Point, steps: int, sprint: bool = False) -> set[Point]:
    seen = {origin}
    frontier = deque([(origin, 0)])
    while frontier:
        p, n = frontier.popleft()
        if n == steps:
            continue
        for edge in EDGES:
            q = at(p, edge)
            if q not in s.tiles or q in seen:
                continue
            if sprint and (
                not can_enter(s.tiles, p, edge)
                or not s.tiles[q].lit
                or q in (loc for name, loc in s.figures.items() if name != "Paladin")
                or boundary(p, q) in s.forces
            ):
                continue
            seen.add(q)
            frontier.append((q, n + 1))
    return seen


def network_ghosts(s: Position) -> int:
    linked = {p for name, p in s.figures.items() if name.startswith("Poltergeist")}
    linked.update(p for p, t in s.tokens.items() if t["Treasure"])
    frontier = {s.figures["Warlock"]}
    connected: set[Point] = set()
    while frontier:
        reached = {
            q for q in linked - connected if any(q == p or surrounding(p, q) for p in frontier)
        }
        connected.update(reached)
        frontier = reached
    return sum(p in connected for name, p in s.figures.items() if name.startswith("Poltergeist"))


def legal(s: Position) -> list[Action]:
    result: list[Action] = []

    def targets(name: str, points):
        result.extend(Action(name, address(p)) for p in sorted(points))

    if s.phase == "done":
        return []
    if s.role == "paladin":
        if s.phase == "shrine":
            return [Action("Gain Fury"), Action("Gain Light"), Action("Pass shrine")]
        p = s.figures["Paladin"]
        result = [Action("Prepare"), Action("End actions")]
        targets("Sprint", reachable(s, p, 2, True))
        targets("Crusade", {p} | {at(p, d) for d in EDGES if can_enter(s.tiles, p, d)})
    elif s.role == "skeletons":
        p = s.figures["Casty"]
        stability = s.stats["Stability"]
        result = [Action("Finish activation")]
        if s.tiles[p].face == "Armory":
            result.append(Action("Arm"))
        if s.tokens.get(p, Counter())["Treasure"] > 0 and "Loot" not in s.used:
            result.append(Action("Loot"))
        if stability:
            for edge in EDGES:
                q = at(p, edge)
                if q in ALL_SPACES and (
                    edge in s.tiles[p].walls
                    or (q in s.tiles and OPPOSITE[edge] in s.tiles[q].walls)
                ):
                    result.append(Action("Breach", edge))
            if sum(t["Cackling skulls"] for t in s.tokens.values()) < 2:
                targets("Casty", {at(p, e) for e in EDGES if at(p, e) in ALL_SPACES})
    elif s.role == "spider":
        result = [Action("Finish Terror phase")]
        if s.stats["Blood"] >= 3 and "Feed" not in s.used:
            result.append(Action("Feed"))
        if sum(t["Web"] for t in s.tokens.values()) >= 6 and "Scare" not in s.used:
            result.extend(Action("Scare", c) for c in sorted(set(s.hand)))
    elif s.role == "manor":
        if s.phase == "walls":
            result = [Action("Skip walls")]
            for p in sorted(s.tiles):
                for edge in ("E", "S"):
                    q = at(p, edge)
                    if can_enter(s.tiles, p, edge) and boundary(p, q) not in s.forces:
                        result.append(Action("Place force wall", address(p) + "-" + address(q)))
        else:
            result = [Action("Finish movement")]
            targets(
                "Move Wraith",
                {
                    at(s.figures["Wraith"], d)
                    for d in EDGES
                    if at(s.figures["Wraith"], d) in s.tiles
                },
            )
    else:
        p = s.figures["Warlock"]
        result = [Action("Syphon"), Action("End actions")]
        targets(
            "Sneak",
            {
                q
                for q in ALL_SPACES
                if distance(p, q) <= 2
                and (q not in s.tiles or not s.tiles[q].lit or s.tiles[q].face == "Pit")
            },
        )
        free = {q for q in s.tiles if surrounding(p, q) and q not in s.figures.values()}
        targets("Summon Poltergeist", {q for q in free if s.tiles[q].lit})
        targets("Conjure Treasure", {q for q in free if not s.tiles[q].lit})
    return result


def step(current: Position, action: Action, owner: str) -> Position:
    if owner != current.role or action not in legal(current):
        raise ValueError("Unavailable action")
    s = deepcopy(current)
    name, v = action.type, action.value
    s.log.append(name + (" · " + v if v else ""))
    s.phase = "done"
    if s.role == "paladin":
        if name in ("Prepare", "Sprint", "Crusade"):
            s.stats["Hero cubes"] -= 1
        if name == "Prepare":
            s.stats["Strength"] += 1
            s.stats["Defense"] += 1
        if name in ("Sprint", "Crusade"):
            origin = s.figures["Paladin"]
            q = point(v)
            s.figures["Paladin"] = q
            if name == "Crusade" and s.figures.get("Poltergeist") == q:
                if s.stats["Strength"] > 1:
                    del s.figures["Poltergeist"]
                    s.stats["Grit"] += 3
                    s.stats["Light"] += 1
                    s.log.append("Poltergeist defeated. Gain 3 Grit and 1 Light.")
                else:
                    s.figures["Paladin"] = origin
                    s.log.append("Attack missed. Retreat to " + address(origin) + ".")
            if name == "Crusade" and s.tiles[s.figures["Paladin"]].face == "Shrine":
                s.phase = "shrine"
        if name in ("Gain Light", "Gain Fury"):
            s.stats[name.split()[1]] += 1
    elif s.role == "skeletons":
        p = s.figures["Casty"]
        if name == "Casty":
            s.stats["Stability"] -= 1
            s.tokens.setdefault(point(v), Counter())["Cackling skulls"] += 1
            s.phase = "activate"
        if name == "Arm":
            s.hand.append("Great Axe")
            s.log.append("Drew Great Axe from the fixture deck.")
        if name == "Loot":
            s.stats["Stability"] += 2
            s.tokens[p]["Treasure"] -= 1
            s.used.add("Loot")
        if name == "Breach":
            s.stats["Stability"] -= 1
            s.tokens.setdefault(p, Counter())["Breach " + v] += 1
    elif s.role == "spider":
        if name in ("Scare", "Feed"):
            if name == "Scare":
                s.hand.remove(v)
            else:
                s.stats["Blood"] -= 3
            s.stats["Terror"] = min(12, s.stats["Terror"] + 1)
            update_dial(s)
            s.used.add(name)
            s.phase = "terror"
    elif s.role == "manor":
        if current.phase == "walls":
            if name == "Place force wall":
                left, right = v.split("-")
                s.forces.add(boundary(point(left), point(right)))
                s.stats["Wall allowance"] -= 1
            s.phase = "wraith"
        elif name == "Move Wraith":
            s.figures["Wraith"] = point(v)
            s.stats["Moves left"] -= 1
            if s.stats["Moves left"]:
                s.phase = "wraith"
    else:
        if name != "End actions":
            s.stats["Magic cubes"] -= 1
        if name == "Sneak":
            s.figures["Warlock"] = point(v)
        if name == "Summon Poltergeist":
            s.figures["Poltergeist 3"] = point(v)
        if name == "Conjure Treasure":
            t = s.tokens.setdefault(point(v), Counter())
            t["Treasure"] += 1
            curses = network_ghosts(s)
            t["Curse"] += curses
            s.log.append(f"Placed {curses} curses under the new treasure.")
        if name == "Syphon":
            s.stats["Curses"] += sum(
                surrounding(s.figures["Warlock"], p)
                for unit, p in s.figures.items()
                if not unit.startswith("Poltergeist")
            )
    return s
