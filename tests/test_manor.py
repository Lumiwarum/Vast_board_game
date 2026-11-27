from collections import Counter

import pytest

from vast.core.match import Match
from vast.core.practice import boundary, point
from vast.core.state import Action


def take(match, name, value=""):
    match.act(match.decision_owner(), Action(name, value))


def opening():
    match = Match()
    while match.role != "manor":
        take(match, "Begin turn")
        take(match, "End turn")
    assert "manorPlan" not in match.observe()
    take(match, "Begin turn")
    assert Action("End turn") not in match.options()
    assert Action("Place Wraith", "D4") not in match.options()
    take(match, "Place Wraith", "D5")
    return match


def test_omens_fund_ordered_optional_powers_and_clear_next_turn():
    m = opening()
    m.manor.portents["walls"] = 1
    for power in ("Move Wraith", "Reveal Tiles", "Reveal Tiles"):
        take(m, "Assign Omen", power)
    with pytest.raises(ValueError):
        take(m, "Assign Omen", "Swap 2 Tiles")
    take(m, "Return Omen", "Reveal Tiles")
    assert m.observe()["unassignedOmens"] == 1
    take(m, "Start powers")
    assert m.board.phase == "reveal"
    take(m, "Skip power", "Reveal Tiles")
    assert m.board.phase == "walls" and m.manor.remaining["walls"] == 1
    take(m, "Skip power", "Place Walls")
    assert m.board.phase == "wraith" and m.manor.remaining["wraith"] == 3
    take(m, "Skip power", "Move Wraith")
    assert m.board.phase == "ritual"
    take(m, "Pass ritual")
    treasure = next(a for a in m.options() if a.type == "Place Treasure")
    take(m, treasure.type, treasure.value)
    m.debug_next_turn("manor")
    take(m, "Begin turn")
    assert m.board.phase == "omen assignment" and m.observe()["unassignedOmens"] == 3
    assert m.manor.portents["walls"] == 1


def test_reveal_orientation_and_spooky_are_required_private_choices():
    m = opening()
    take(m, "Assign Omen", "Reveal Tiles")
    take(m, "Start powers")
    with pytest.raises(ValueError):
        take(m, "Reveal tile", "D7")
    take(m, "Reveal tile", "C7")
    state = m.observe()
    assert "orientation" not in state and state["rooms"]["C7"] == "Poltergeist"
    assert "End turn" not in {action.type for action in m.options()}
    assert all(a.type == "Place revealed Poltergeist" for a in m.options())
    take(m, "Place revealed Poltergeist", "C7")
    assert m.board.figures["Poltergeist"] == point("C7") and m.board.phase == "ritual"


def test_shift_carries_pieces_and_pauses_for_skittish_before_orientation():
    m = opening()
    s = m.board
    origin, target = point("D5"), point("C5")
    tile = s.tiles[origin]
    tile.lit = True
    wall = boundary(origin, point("D4"))
    s.forces.add(wall)
    s.tokens[origin] = Counter(Treasure=1)
    s.figures["Warlock"] = target
    take(m, "Assign Omen", "Shift 1 Tile")
    take(m, "Start powers")
    take(m, "Select tile", "D5")
    with pytest.raises(ValueError):
        take(m, "Shift tile", "A1")
    take(m, "Shift tile", "C5")
    state = m.observe()
    assert state["role"] == "warlock" and state["covered"] and "orientation" not in state
    assert s.tiles[target] is tile and s.figures["Wraith"] == target
    assert s.tokens[target]["Treasure"] == 1 and wall not in s.forces
    take(m, "Begin turn")
    assert "orientation" not in m.observe()
    flee = next(iter(m.options()))
    take(m, flee.type, flee.value)
    take(m, "Begin turn")
    assert "orientation" not in m.observe()
    assert m.board.phase == "ritual"


def test_swap_carries_both_tiles_and_their_contents():
    m = opening()
    s = m.board
    left, right = point("D4"), point("E4")
    s.figures["Warlock"] = right
    left_tile, right_tile = s.tiles[left], s.tiles[right]
    s.tokens[left] = Counter(Blood=1)
    s.tokens[right] = Counter(Treasure=1, Curse=2)
    take(m, "Assign Omen", "Swap 2 Tiles")
    take(m, "Start powers")
    take(m, "Select tile", "D4")
    with pytest.raises(ValueError):
        take(m, "Swap tiles", "D7")
    take(m, "Swap tiles", "E4")
    assert s.tiles[left] is right_tile and s.tiles[right] is left_tile
    assert s.tokens[left]["Curse"] == 2 and s.tokens[right]["Blood"] == 1
    assert s.figures["Warlock"] == left and s.figures["Giant Spider"] == right
    assert not m.skittish and "orientation" not in m.observe()
    assert m.board.phase == "ritual"


def test_rotate_both_tiles_completes_automatic_facings_and_keeps_pieces_in_place():
    m = opening()
    s = m.board
    left, right = point("D4"), point("E4")
    s.figures["Warlock"] = right
    s.tiles[right].lit = True
    wall = boundary(left, right)
    s.forces.add(wall)
    take(m, "Assign Omen", "Swap 2 Tiles")
    take(m, "Start powers")
    take(m, "Select tile", "D4")
    take(m, "Rotate both tiles", "E4")
    assert s.figures["Warlock"] == right and s.figures["Giant Spider"] == left
    assert wall not in s.forces and not m.skittish
    assert "orientation" not in m.observe()
    assert not m.manor.orient
    assert s.phase == "ritual"


def test_wall_power_uses_only_open_tile_edges_and_available_supply():
    m = opening()
    s = m.board
    take(m, "Assign Omen", "Place Walls")
    take(m, "Assign Omen", "Place Walls")
    take(m, "Start powers")
    for row in range(5):
        s.forces.add(boundary((0, row), (1, row)))
    with pytest.raises(ValueError):
        take(m, "Place force wall", "A1-A2")
    take(m, "Place force wall", "D4-D5")
    assert m.available("Force Wall") == 0
    assert m.manor.remaining["walls"] == 1
    assert not any(a.type == "Place force wall" for a in m.options())
    take(m, "Skip power", "Place Walls")
    assert m.board.phase == "ritual"
