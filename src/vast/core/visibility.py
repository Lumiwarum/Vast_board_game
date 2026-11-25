"""Straight-line visibility on the shared live board."""

from .practice import boundary, can_enter
from .state import EDGES, at


def visible_spaces(board, origin, max_range=None):
    if origin not in board.tiles:
        return set()
    visible = {origin}
    for edge in EDGES:
        cursor = origin
        distance = 0
        while max_range is None or distance < max_range:
            target = at(cursor, edge)
            if not can_enter(board.tiles, cursor, edge) or boundary(cursor, target) in board.forces:
                break
            visible.add(target)
            if not board.tiles[target].lit:
                break
            cursor = target
            distance += 1
    return visible
