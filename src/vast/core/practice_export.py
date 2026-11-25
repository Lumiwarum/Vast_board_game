"""Build a compact graph of legal decisions for each finite offline practice position."""

from dataclasses import asdict

from . import endgames, practice
from .practice import Position, address
from .tile_faces import assign_practice_faces, public_art


def public_node(s: Position) -> dict:
    return {
        "phase": s.phase,
        "stats": s.stats,
        "figures": {u: address(p) for u, p in s.figures.items()},
        "markers": {
            address(p): {k: n for k, n in t.items() if n}
            for p, t in s.tokens.items()
            if any(t.values())
        },
        "walls": [[address(a), address(b)] for a, b in sorted(s.forces)],
        "hand": s.hand,
        "actions": [],
    }


def graph(role: str, victory: bool = False) -> dict:
    rules = endgames if victory else practice
    states: list[dict] = []
    seen: dict[tuple, int] = {}

    def visit(s: Position) -> int:
        key = (
            s.phase,
            tuple(sorted(s.stats.items())),
            tuple(sorted(s.figures.items())),
            tuple((p, tuple(sorted(t.items()))) for p, t in sorted(s.tokens.items())),
            tuple(sorted(s.forces)),
            tuple(s.hand),
            tuple(sorted(s.used)),
        )
        if key in seen:
            return seen[key]
        index = len(states)
        seen[key] = index
        node = public_node(s)
        states.append(node)
        for action in rules.legal(s):
            following = rules.step(s, action, role)
            node["actions"].append(
                {**asdict(action), "next": visit(following), "events": following.log[len(s.log) :]}
            )
        return index

    opening = rules.fixture(role)
    assign_practice_faces(opening.tiles)
    visit(opening)
    return {
        "title": rules.TITLES[role],
        "brief": rules.BRIEFS[role],
        "states": states,
        "rooms": {
            address(p): {"face": t.face, "lit": t.lit, "walls": t.walls, **public_art(t)}
            for p, t in opening.tiles.items()
        },
    }
