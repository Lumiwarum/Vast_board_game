from collections import Counter

import pytest

from vast.core.match import Match
from vast.core.practice import boundary, point
from vast.core.state import Action, Tile


def take(match, name, value=""):
    match.act(match.decision_owner(), Action(name, value))


def opening(role):
    match = Match()
    take(match, "Begin turn")
    while match.role != role:
        if match.role == "manor":
            take(match, "Place Wraith", "B2")
            take(match, "Start powers")
            take(match, "Pass ritual")
            treasure = next(a for a in match.options() if a.type == "Place Treasure")
            take(match, treasure.type, treasure.value)
        take(match, "End turn")
        take(match, "Begin turn")
    return match


def test_manor_ritual_portent_and_refill_exclude_completed_cards():
    match = opening("manor")
    manor, s = match.manor, match.board
    take(match, "Place Wraith", "B2")
    card = "1 Seal · E N E"
    s.hand = [card]
    manor.deck.clear()
    manor.discard[:] = ["1 Seal · E E E"]
    for space in ("B2", "C2", "C1", "D1"):
        s.tiles[point(space)] = Tile("Hall", True)
    take(match, "Start powers")
    ritual = Action("Perform ritual", card + " | 0°")
    edge = boundary(point("C2"), point("C1"))
    s.forces.add(edge)
    before = match.revision, match.crusade.rng.getstate()
    with pytest.raises(ValueError):
        match.act("manor", ritual)
    assert (match.revision, match.crusade.rng.getstate()) == before
    s.forces.remove(edge)
    match.act("manor", ritual)
    assert s.stats["Seals"] == 1 and manor.portents["ritual_draw"] == 1
    assert s.figures["Wraith"] == point("D1") and s.figures["Poltergeist"] == point("C1")
    assert manor.completed == [card]
    assert Action("Draw Rituals") not in match.options()
    assert Action("End turn") not in match.options()
    target = next(a for a in match.options() if a.type == "Place Treasure")
    match.act("manor", target)
    take(match, "Draw Rituals")
    assert s.hand == ["1 Seal · E E E"] and not manor.discard
    assert Action("End turn") in match.options() and manor.portents["ritual_draw"] == 1


def test_manor_funds_two_treasures_and_discards_down_to_five():
    match = opening("manor")
    take(match, "Place Wraith", "B2")
    for _ in range(3):
        take(match, "Assign Omen", "Place Treasures and Draw Rituals")
    take(match, "Start powers")
    take(match, "Pass ritual")
    for _ in range(2):
        target = next(a for a in match.options() if a.type == "Place Treasure")
        match.act("manor", target)
        assert target not in match.options()
    take(match, "Draw Rituals")
    assert len(match.board.hand) == 6
    assert not any(a.type == "End turn" for a in match.options())
    card = match.board.hand[0]
    take(match, "Discard Ritual", card)
    assert match.manor.discard == [card] and len(match.board.hand) == 5
    assert not +match.manor.omens and Action("End turn") in match.options()


def test_warlock_chooses_a_figure_free_tile_at_first_turn():
    match = opening("warlock")
    assert "Warlock" not in match.board.figures
    assert {a.type for a in match.options()} == {"Place Warlock"}
    with pytest.raises(ValueError):
        take(match, "Place Warlock", "D4")
    take(match, "Place Warlock", "E4")
    assert match.board.figures["Warlock"] == point("E4")
    assert Action("Continue to magic actions") in match.options()
    assert not any(a.type == "Place Warlock" for a in match.options())


def test_spider_lays_and_hatches_eggs_with_the_correct_card_costs():
    match = opening("spider")
    s = match.board
    s.hand[:] = ["Eyes", "Fangs", "Webs"]
    take(match, "Finish Terror phase")
    take(match, "Lay Egg", "Eyes + Fangs")
    with pytest.raises(ValueError):
        take(match, "Place Egg", "D7")
    assert len(s.hand) == 3
    take(match, "Place Egg", "D4")
    p = point("D4")
    s.tokens[p] = Counter(Blood=3, Web=2)
    assert Action("Collect Blood", "D4") not in match.options()
    take(match, "Lay Egg", "Webs")
    take(match, "Place Egg", "D4")
    assert len(match.spider.egg_tiles()) == 1 and match.available("Egg") == 1
    s.hand[:] = ["Webs"]
    assert Action("Lay Egg", "Webs") not in match.options()
    # Tend spends one Blood to put one token on each egg tile, even with stacked eggs.
    del s.figures["Giant Spider"]
    s.figures["Sorcerer"] = p
    match.spider.form = "Sorcerer"
    s.stats["Blood"] = 1
    take(match, "Tend")
    assert match.available("Egg") == 2 and s.stats["Terror"] == 2
    assert s.stats["Blood"] == 0 and s.tokens[p] == Counter(Web=2)


def test_spider_manually_collects_blood_during_terror_and_other_spiderlings_movement():
    match = opening("spider")
    s = match.board
    s.tokens[point("D4")] = Counter(Blood=1)
    take(match, "Collect Blood", "D4")
    assert s.stats["Blood"] == 1 and s.phase == "terror"

    del s.figures["Giant Spider"]
    s.figures.update({"Spiderling 1": point("D4"), "Spiderling 2": point("D5"),
                      "Spiderling 3": point("E4"), "Egg 1": point("E4")})
    match.spider.form = "Spiderlings"
    s.tokens[point("D5")] = Counter(Blood=1)
    s.tokens[point("E4")] = Counter(Blood=1)
    take(match, "Finish Terror phase")
    take(match, "Move Spiderling 1", "C4")
    assert s.tokens[point("D5")]["Blood"] == 1
    with pytest.raises(ValueError):
        take(match, "Collect Blood", "E4")
    take(match, "Collect Blood", "D5")
    assert s.stats["Blood"] == 2
    assert match.spider.active_mover == "Spiderling 1"


def test_eyes_grants_reveal_blood_but_leaves_token_on_egg_tile():
    match = opening("spider")
    s = match.board
    origin, target = point("D4"), point("C4")
    del s.figures["Giant Spider"]
    s.figures.update({"Sorcerer": origin, "Egg 1": target})
    match.spider.form = "Sorcerer"
    s.tiles[target] = Tile("Blood", False, tile_id="sheet-3-04")
    s.hand[:] = ["Eyes"]
    take(match, "Finish Terror phase")
    take(match, "Cast Eyes", "Eyes")
    take(match, "Reveal with Eyes", "C4")
    assert s.stats["Blood"] == 1 and s.tokens[target]["Blood"] == 1
    take(match, "Move Sorcerer", "C4")
    with pytest.raises(ValueError):
        take(match, "Collect Blood", "C4")
    assert s.stats["Blood"] == 1 and s.tokens[target]["Blood"] == 1


def test_skeleton_gear_actions_require_ownership_and_payment():
    match = opening("skeletons")
    sk, s = match.skeletons, match.board
    sk.place("Casty", "D4")
    sk.equipped.update({"Runestone", "Ash Staff"})
    s.tokens[point("E4")] = Counter(Web=2, Lamp=1)
    s.tokens[point("C7")] = Counter({"Cackling skulls": 1})
    sk.queue = ["Casty"]
    sk.next()
    take(match, "Runestone", "C7-D5")
    assert s.tokens[point("D5")]["Cackling skulls"] == 1
    s.stats["Stability"] = 0
    with pytest.raises(ValueError):
        take(match, "Ash Staff", "E4")
    s.stats["Stability"] = 1
    take(match, "Ash Staff", "E4")
    assert s.stats["Stability"] == 0 and not s.tokens[point("E4")]
    sk.place("Shooty", "D4")
    sk.equipped.update({"Bomb Bag", "Blight Arrow"})
    sk.queue = ["Shooty"]
    sk.next()
    s.tiles[point("D4")].face = "Blood"
    s.tokens[point("E4")]["Web"] = 2
    s.stats["Stability"] = 2
    take(match, "Blight Arrow", "E")
    take(match, "Bomb Bag Pit")
    assert not s.tokens[point("E4")]["Web"] and match.available("Pit") == 3
    assert sk.is_pit(point("D4")) and s.stats["Stability"] == 0


def test_paladin_caps_grit_fury_and_light_with_lamps():
    match = opening("paladin")
    s = match.board
    s.stats.update(Grit=44, Fury=4, Light=6)
    s.tokens[point("D7")] = Counter(Lamp=1)
    take(match, "Crusade", "C7")
    match.gain("paladin", "Fury", 3)
    match.gain("paladin", "Light", 3)
    assert (s.stats["Grit"], s.stats["Fury"], s.stats["Light"]) == (45, 5, 7)
    assert match.available("Light") == match.available("Fury") == 0


def test_stabby_poison_stacks_with_kukri_and_resolves_armor_before_victory():
    match = opening("skeletons")
    sk, s = match.skeletons, match.board
    sk.place("Stabby", "D7")
    sk.place("Slashy", "C7")
    sk.equipped.update({"Poison", "Kukri"})
    sk.queue = ["Stabby"]
    sk.next()
    s.stats["Stability"] = 3
    paladin = match.players["paladin"].stats
    paladin.update(Health=1, Grit=12)
    match.paladin_cards.played.add("Armor")
    take(match, "Strike", "Paladin")
    take(match, "Use Stabby")
    assert paladin["Grit"] == 6 and Action("Use Stabby") not in match.options()
    take(match, "Use Poison")
    assert "Poison" not in sk.equipped and s.stats["Stability"] == 0
    take(match, "Pass Stabby")
    assert match.covered and match.decision_owner() == "paladin" and not match.winner
    take(match, "Begin turn")
    take(match, "Use Armor")
    assert "Armor" in match.paladin_cards.box and match.winner == "skeletons"


def test_manor_wins_immediately_with_a_rotated_ritual():
    match = opening("manor")
    s = match.board
    take(match, "Place Wraith", "B2")
    card = "1 Seal · E E E"
    s.hand = [card]
    s.stats["Seals"] = 13
    for space in ("B2", "B3", "B4", "B5"):
        s.tiles[point(space)] = Tile("Hall", True)
    take(match, "Start powers")
    assert Action("Perform ritual", card + " | 0°") not in match.options()
    take(match, "Perform ritual", card + " | 90°")
    assert match.winner == "manor" and not match.options()
    assert s.figures["Wraith"] == point("B5") and s.stats["Seals"] == 14
