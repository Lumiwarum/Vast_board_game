"""Retail victory decisions in isolated late-game positions."""

from collections import Counter
from copy import deepcopy

from .engine import can_enter
from .practice import Position, address, boundary, distance, point, profile, surrounding
from .state import EDGES, Action, Tile, at

TITLES = {
    "paladin": "The last Spiderling",
    "skeletons": "Shooty's clear shot",
    "spider": "Escape through the Entrance",
    "manor": "The final ritual",
    "warlock": "The fifth domination",
}
BRIEFS = {
    "paladin": "During a Crusade, the Paladin shares a room with the last Spiderling. Tiny makes this attack optional.",
    "skeletons": "Shooty has finished moving. The Paladin has one Health. Choose whether to pay for her ranged Strike.",
    "spider": "The Giant Spider has twelve Terror and one movement step left. Choose her destination.",
    "manor": "With eleven Seals, test the six-step straight ritual in hand. Its entire path must be clear.",
    "warlock": "Four domination slots are filled. The remaining slot requires five curses. Choose an eligible piece or decline.",
}

RITUAL_CARD = "3 Seals · E E E E E E"


def fixture(role: str) -> Position:
    rooms = {(x, 3): Tile("Starting pit" if x==3 else "Pit", True) for x in range(7)}
    if role == "paladin":
        return Position(
            role,
            "attack",
            rooms,
            {"Paladin": (3, 3), "Spiderling": (3, 3)},
            {"Strength": 3, "Spider Defense": 2, "Spiderlings left": 1, "Light": 0},
        )
    if role == "skeletons":
        rooms[1, 3] = Tile("Blood", True)
        return Position(
            role,
            "ranged",
            rooms,
            {"Shooty": (1, 3), "Paladin": (3, 3)},
            {"Stability": 2, "Paladin Health": 1, "Paladin Defense": 0},
        )
    if role == "spider":
        rooms = {
            (3, 6): Tile("Entrance", True, "N"),
            (2, 6): Tile("Dark", False),
            (4, 6): Tile("Dark", False),
        }
        return Position(
            role, "escape", rooms, {"Giant Spider": (3, 6)}, {"Terror": 12, "Moves left": 1}
        )
    if role == "manor":
        return Position(
            role, "ritual", rooms, {"Wraith": (0, 3)}, {"Seals": 11}, hand=[RITUAL_CARD]
        )
    if role == "warlock":
        return Position(
            role,
            "dominate",
            rooms,
            {"Warlock": (3, 3), "Poltergeist": (2, 3)},
            {"Dominated pieces": 4, "Spells": 9},
            {(2, 3): Counter(Curse=5), (4, 3): Counter(Treasure=1, Curse=6)},
        )
    raise ValueError("Unknown faction")


def path_open(s: Position, start: tuple[int, int], edges: list[str], ritual: bool) -> bool:
    p = start
    if p not in s.tiles or (ritual and not s.tiles[p].lit):
        return False
    for i, edge in enumerate(edges):
        q = at(p, edge)
        if not can_enter(s.tiles, p, edge) or boundary(p, q) in s.forces:
            return False
        if not s.tiles[q].lit and (ritual or i < len(edges) - 1):
            return False
        if ritual and q in s.figures.values():
            return False
        p = q
    return True


def legal(s: Position) -> list[Action]:
    if s.phase in ("won", "done"):
        return []
    if s.role == "paladin":
        moves = [Action("Pass attack")]
        if s.figures["Spiderling"] == s.figures["Paladin"]:
            moves.append(Action("Attack Spiderling", address(s.figures["Spiderling"])))
        return moves
    if s.role == "skeletons":
        moves = [Action("Finish activation")]
        p = s.figures["Shooty"]
        q = s.figures["Paladin"]
        if s.stats["Stability"] >= 2 and distance(p, q) == 2:
            for edge in EDGES:
                if at(at(p, edge), edge) == q and path_open(s, p, [edge, edge], False):
                    moves.append(Action("Ranged Strike", address(q)))
        return moves
    if s.role == "spider":
        p = s.figures["Giant Spider"]
        moves = [Action("Finish movement")]
        if s.stats["Moves left"]:
            moves.extend(
                Action("Move", address(at(p, e))) for e in EDGES if can_enter(s.tiles, p, e)
            )
            if (
                p == (3, 6)
                and s.tiles[p].face == "Entrance"
                and "S" not in s.tiles[p].walls
                and s.stats["Terror"] >= 12
            ):
                moves.append(Action("Escape", "South staircase"))
        return moves
    if s.role == "manor":
        moves = [Action("Pass ritual")]
        if RITUAL_CARD in s.hand:
            for e in EDGES:
                if path_open(s, s.figures["Wraith"], [e] * 6, True):
                    moves.append(Action("Perform ritual", e))
        return moves
    moves = [Action("Decline domination")]
    threshold = profile("paladin_warlock_profiles.json")["warlock"]["domination_slots"][3][
        "minimum_curses"
    ]
    for p, t in sorted(s.tokens.items()):
        eligible_piece = t["Treasure"] > 0 or s.figures.get("Poltergeist") == p
        if eligible_piece and surrounding(s.figures["Warlock"], p) and t["Curse"] >= threshold:
            moves.append(Action("Dominate", address(p)))
    return moves


def step(current: Position, action: Action, owner: str) -> Position:
    if current.role != owner or action not in legal(current):
        raise ValueError("Unavailable action")
    s = deepcopy(current)
    s.phase = "done"
    s.log.append(action.type + (" · " + action.value if action.value else ""))
    won = False
    if action.type == "Attack Spiderling":
        if s.stats["Strength"] > s.stats["Spider Defense"]:
            del s.figures["Spiderling"]
            s.stats["Spiderlings left"] -= 1
            s.stats["Light"] += 1
            won = s.stats["Spiderlings left"] == 0
    elif action.type == "Ranged Strike":
        s.stats["Stability"] -= 2
        if 1 > s.stats["Paladin Defense"]:
            s.stats["Paladin Health"] -= 1
            won = s.stats["Paladin Health"] == 0
    elif action.type in ("Escape", "Move"):
        s.stats["Moves left"] -= 1
        if action.type == "Escape":
            del s.figures["Giant Spider"]
            won = True
        else:
            s.figures["Giant Spider"] = point(action.value)
    elif action.type == "Perform ritual":
        s.hand.remove(RITUAL_CARD)
        p = s.figures["Wraith"]
        for n in range(6):
            p = at(p, action.value)
            if n == 2:
                s.figures["Poltergeist"] = p
        s.figures["Wraith"] = p
        s.stats["Seals"] = min(14, s.stats["Seals"] + 3)
        won = s.stats["Seals"] == 14
    elif action.type == "Dominate":
        p = point(action.value)
        t = s.tokens[p]
        if t["Treasure"]:
            t["Treasure"] -= 1
        else:
            del s.figures["Poltergeist"]
        del t["Curse"]
        s.stats["Dominated pieces"] += 1
        # The fixture begins at the top of the Spells track.
        s.stats["Magic cubes gained"] = 1
        won = s.stats["Dominated pieces"] == 5
    if won:
        s.phase = "won"
        s.log.append(s.role.title() + " wins.")
    return s
