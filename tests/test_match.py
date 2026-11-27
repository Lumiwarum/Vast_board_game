from collections import Counter

import pytest

from vast.core.match import ScenarioMatch as Match, ORDER
from vast.core.match import Match as LiveMatch
from vast.core.state import Action
from vast.core.practice import boundary


def take(m, name, target=""):
    m.act(m.role, Action(name, target))


def pass_live_turn(m):
    if m.role == "manor" and "Wraith" not in m.board.figures:
        take(m, "Place Wraith", "B2")
    if m.role == "manor":
        take(m, "Start powers")
        take(m, "Pass ritual")
        target = next((p for p in ("C7", "E7") if Action("Place Treasure", p) in m.options()), None)
        if target:
            take(m, "Place Treasure", target)
    take(m, "End turn")


@pytest.mark.parametrize(("role", "route"), [
    ("paladin", [("Prepare",)] * 5 + [("Crusade", "C6"), ("Attack Spiderling", "C6")]),
    ("skeletons", [("Move", "C5"), ("Finish moving",), ("Ranged Strike", "C7")]),
    ("spider", [("Become Giant Spider",), ("Feed",), ("Finish Terror phase",),
                ("Move", "C7"), ("Move", "D7"), ("Escape", "South staircase")]),
    ("manor", [("Skip walls",), ("Finish movement",), ("Perform ritual", "E")]),
    ("warlock", [("Dominate", "E5")]),
])
def test_shared_scenario_can_finish(role, route):
    m = Match()
    while m.role != role:
        take(m, "Begin turn")
        take(m, "End turn")
    take(m, "Begin turn")
    for action in route:
        take(m, *action)
    assert m.winner == role
    assert not m.options()


def test_round_handoff_preserves_board_and_rejects_wrong_seat():
    m = Match()
    take(m, "Begin turn")
    take(m, "Crusade", "D7")
    for role in ORDER:
        assert m.role == role
        if m.covered:
            assert "hand" not in m.observe()
            take(m, "Begin turn")
        with pytest.raises(ValueError):
            m.act("spectator", Action("End turn"))
        take(m, "End turn")
    take(m, "Begin turn")
    assert m.round == 2
    assert m.observe()["figures"]["Paladin"] == "D7"
    assert m.board.stats["Hero cubes"] == 6


def test_live_ritual_card_is_visible_only_during_manor_turn():
    m = LiveMatch()
    while m.role != "manor":
        take(m, "Begin turn")
        assert "ritualCard" not in m.observe()
        take(m, "End turn")
    assert "ritualCard" not in m.observe()
    take(m, "Begin turn")
    state = m.observe()
    assert len(state["ritualHand"]) == 3
    assert set(state["ritualHand"]) == state["ritualCards"].keys()
    assert all(action["type"] != "Perform ritual" for action in state["actions"])
    pass_live_turn(m)
    assert "ritualCard" not in m.observe()
    assert "ritualHand" not in m.observe()


def test_live_warlock_distributes_curses_on_next_turn():
    m = LiveMatch()
    while m.role != "warlock":
        take(m, "Begin turn")
        pass_live_turn(m)
    take(m, "Begin turn")
    take(m, "Place Warlock", "E4")
    warlock = m.board
    warlock.tokens[3, 3] = Counter(Treasure=1)
    warlock.tokens[4, 3] = Counter(Treasure=1)
    take(m, "Continue to magic actions")
    take(m, "Syphon")
    carried = m.board.stats["Curses"]
    assert carried > 0
    take(m, "End turn")
    assert not any(m.board.tokens[space]["Curse"] for space in ((3, 3), (4, 3)))
    assert m.players["warlock"].stats["Curses"] == carried
    while m.role != "warlock":
        take(m, "Begin turn")
        if m.role == "spider":
            take(m, "Choose form", "Giant Spider")
        pass_live_turn(m)
    take(m, "Begin turn")
    take(m, "Assign extra curse", "E4")
    counts = [m.board.tokens[space]["Curse"] for space in ((3, 3), (4, 3))]
    assert sum(counts) == carried and abs(counts[0] - counts[1]) <= 1
    assert m.board.stats["Curses"] == 0


@pytest.mark.parametrize(("slot", "minimum"), [(3, 4), (4, 5)])
def test_live_warlock_can_spend_domination_cube_same_turn(slot, minimum):
    m = LiveMatch()
    while m.role != "warlock":
        take(m, "Begin turn")
        pass_live_turn(m)
    take(m, "Begin turn")
    take(m, "Place Warlock", "E4")
    stats = m.board.stats
    tokens = Counter(Treasure=1, Curse=minimum - 1)
    m.board.tokens[3, 3] = tokens
    action = Action(f"Dominate (slot {slot})", "D4")
    before = m.revision
    with pytest.raises(ValueError):
        m.act("warlock", action)
    assert m.revision == before and stats["Magic cubes"] == 3
    assert tokens == Counter(Treasure=1, Curse=minimum - 1)
    tokens["Curse"] += 1
    m.act("warlock", action)
    assert stats["Magic cubes"] == 4
    assert stats["Dominated pieces"] == 1 and not m.winner
    assert m.available("Curse") == 20 and stats["Spells"] == 1
    take(m, "Continue to magic actions")
    for _ in range(4):
        take(m, "Syphon")
    assert m.board.stats["Magic cubes"] == 0


@pytest.mark.parametrize(("kind", "placement", "limit"), [
    ("Treasure", "Conjure Treasure", 10),
    ("Poltergeist", "Summon Poltergeist", 9),
])
def test_dominated_piece_stays_in_slot_and_counts_against_placement(kind, placement, limit):
    m = LiveMatch()
    while m.role != "warlock":
        take(m, "Begin turn")
        pass_live_turn(m)
    take(m, "Begin turn")
    take(m, "Place Warlock", "E4")
    s = m.board
    s.tokens.get((2, 6), Counter()).pop("Treasure", None)
    target, reserve = (3, 3), (0, 0)
    s.tokens[target] = Counter(Curse=3)
    if kind == "Treasure":
        s.tokens[target]["Treasure"] = 1
        s.tokens[reserve] = Counter(Treasure=limit - 1)
    else:
        s.figures["Poltergeist"] = target
        for index in range(2, limit + 1):
            s.figures[f"Poltergeist {index}"] = reserve
        s.tiles[3, 4].lit = True
    take(m, "Dominate (slot 1)", "D4")
    assert m.observe()["dominatedSlots"][0] == {"kind": kind, "name": kind}
    assert m.observe()["supplies"][kind] == 0
    take(m, "Continue to magic actions")
    action = Action(placement, "D5")
    revision, rng = m.revision, m.crusade.rng.getstate()
    with pytest.raises(ValueError):
        m.act("warlock", action)
    assert m.revision == revision and m.crusade.rng.getstate() == rng
    assert s.stats["Magic cubes"] == 3
    if kind == "Treasure":
        s.tokens[reserve]["Treasure"] -= 1
    else:
        del s.figures["Poltergeist 2"]
    m.act("warlock", action)
    assert m.available(kind) == 0
    if kind == "Poltergeist":
        assert s.figures["Poltergeist 2"] == (3, 4)
        assert "Poltergeist" not in s.figures


def test_warlock_chooses_remainder_per_piece_without_balancing_old_curses():
    m = LiveMatch()
    while m.role != "warlock":
        take(m, "Begin turn")
        pass_live_turn(m)
    take(m, "Begin turn")
    s = m.board
    combined, other = (3, 3), (4, 2)
    s.tokens[combined] = Counter(Treasure=1, Curse=4)
    s.tokens[other] = Counter(Treasure=1)
    s.figures["Poltergeist"] = combined
    s.stats["Curses"] = 5
    take(m, "Place Warlock", "E4")
    assert s.stats["Curses"] == 2 and s.phase == "spread curses"
    assert m.curse_count(combined, "Treasure 1") == 5
    assert m.curse_count(combined, "Poltergeist") == 1
    assert m.curse_count(other, "Treasure 1") == 1
    take(m, "Assign extra curse", "D4 | Poltergeist")
    revision = m.revision
    with pytest.raises(ValueError):
        take(m, "Assign extra curse", "D4 | Poltergeist")
    assert m.revision == revision and s.stats["Curses"] == 1
    assert Action("Continue to magic actions") not in m.options()
    take(m, "Assign extra curse", "E3")
    assert m.curse_count(other, "Treasure 1") == 2
    free = m.available("Curse")
    take(m, "Dominate (slot 1)", "D4 | Treasure 1")
    assert m.available("Curse") == free + 5
    assert m.curse_count(combined, "Poltergeist") == 2 and s.phase == "dominate"


def test_force_wall_and_breach_supplies_gate_paladin_cards():
    m = LiveMatch()
    take(m, "Begin turn")
    s = m.board
    m.paladin_cards.played.add("Conjure")
    s.stats["Fury"] = 1
    for x in range(6):
        s.forces.add(boundary((x, 0), (x + 1, 0)))
    assert not any(a.type == "Conjure" for a in m.options())
    s.forces.pop()
    assert Action("Conjure", "W") in m.options()
    for x in range(6):
        s.tokens[x, 0] = Counter({"Breach S": 1})
    s.tokens[0, 1] = Counter({"Breach E": 1, "Breach S": 1})
    assert Action("Vigor breach", "N") not in m.options()
    s.tokens[0, 1].pop("Breach E")
    take(m, "Vigor breach", "N")
    assert s.tokens[3, 6]["Breach N"] == 1 and m.available("Breach") == 0
