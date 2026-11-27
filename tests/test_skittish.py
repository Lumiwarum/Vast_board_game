import pytest

from vast.core.match import Match
from vast.core.practice import distance, point
from vast.core.state import Action


def take(match, name, value=""):
    match.act(match.decision_owner(), Action(name, value))


@pytest.mark.parametrize(("role", "move", "target"), [
    ("paladin", "Crusade", "C7"),
    ("paladin", "Sprint step", "C7"),
    ("spider", "Move Giant Spider", "E4"),
    ("skeletons", "Move", "D5"),
    ("manor", "Move Wraith", "D4"),
])
def test_enemy_entry_interrupts_and_resumes_the_same_turn(role, move, target):
    m = Match()
    while m.role != role:
        take(m, "Begin turn")
        take(m, "End turn")
    take(m, "Begin turn")
    destination = point(target)
    m.board.figures["Warlock"] = destination
    if move == "Sprint step":
        m.board.tiles[destination].lit = True
        take(m, "Start Sprint")
    elif role == "spider":
        take(m, "Finish Terror phase")
    elif role == "skeletons":
        m.skeletons.place(m.skeletons.active, "D4")
    elif role == "manor":
        take(m, "Place Wraith", "D3")
        take(m, "Assign Omen", "Move Wraith")
        take(m, "Start powers")
    stats = m.players["warlock"].stats
    stats["Curses"] = 5
    if role == "manor":
        m.dominated_slots[4] = {"kind": "Treasure", "name": "Treasure"}
    take(m, move, target)
    covered = m.observe()
    assert covered["role"] == "warlock" and covered["covered"]
    assert "hand" not in covered and "orientation" not in covered
    take(m, "Begin turn")
    before = m.observe()
    assert before["phase"] == "skittish" and not before["hand"]
    assert "orientation" not in before and "spiderHand" not in before and "march" not in before
    assert all(a["type"] == "Flee" for a in before["actions"])
    allowed = {a["value"] for a in before["actions"]}
    assert {distance(destination, point(space)) for space in allowed} == {2}
    with pytest.raises(ValueError):
        m.act(role, Action("Flee", min(allowed)))
    with pytest.raises(ValueError):
        take(m, "Flee", target)
    assert m.observe() == before
    take(m, "Flee", min(allowed))
    assert stats["Curses"] == (4 if role == "manor" else 3) and stats["Spells"] == 1
    assert m.observe()["role"] == role and m.covered and m.round == 1
    take(m, "Begin turn")
    assert m.observe()["role"] == role and not m.covered
    if move == "Crusade":
        assert "orientation" not in m.observe()
        assert m.board.tiles[destination].lit
    elif move == "Sprint step":
        assert Action("Finish Sprint") in m.options()


def test_revealing_warlocks_tile_without_a_figure_entering_does_not_interrupt():
    m = Match()
    take(m, "Begin turn")
    m.paladin_cards.played.add("Divination")
    m.board.stats["Light"] = 1
    m.board.figures["Warlock"] = point("C7")
    take(m, "Divination", "C7")
    assert m.board.tiles[point("C7")].lit
    assert m.board.figures["Warlock"] == point("C7")
    assert m.decision_owner() == "paladin" and not m.covered


def test_warlock_sneaking_onto_an_enemy_does_not_trigger_skittish():
    m = Match()
    while m.role != "warlock":
        take(m, "Begin turn")
        if m.role == "manor":
            take(m, "Place Wraith", "B2")
            take(m, "Start powers")
            take(m, "Pass ritual")
            treasure = next(a for a in m.options() if a.type == "Place Treasure")
            take(m, treasure.type, treasure.value)
        take(m, "End turn")
    take(m, "Begin turn")
    take(m, "Place Warlock", "E4")
    take(m, "Continue to magic actions")
    take(m, "Sneak", "D4")
    assert m.board.figures["Warlock"] == m.board.figures["Giant Spider"]
    assert not m.skittish and not m.covered
