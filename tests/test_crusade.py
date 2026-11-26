from collections import Counter

import pytest

from vast.core.match import Match
from vast.core.state import Action


def take(m, name, value=""):
    m.act(m.observe()["role"], Action(name, value))


def open_match():
    m = Match()
    take(m, "Begin turn")
    return m


def test_reveal_prepare_timing_and_immediate_grit():
    m = open_match()
    m.board.stats["Grit"] = 5
    take(m, "Crusade", "C7")
    preview = m.observe()["orientation"]
    assert preview["art"].removeprefix("workshop-tile-") == "sheet-5-14.png"
    assert set(preview["walls"]) == {"90", "270"}
    before = m.revision
    with pytest.raises(ValueError):
        take(m, "Orient room", "0")
    assert before == m.revision
    take(m, "Prepare")
    take(m, "Orient room", "270")
    assert m.board.stats["Hero cubes"] == 2
    take(m, "Choose opponent", "Poltergeist")
    take(m, "Prepare")
    take(m, "Resolve encounter", "Poltergeist")
    assert (m.board.stats["Grit"], m.board.stats["Light"]) == (10, 1)
    assert Action("Crusade", "C7") in m.options()


def test_forced_priority_ties_shrine_and_two_treasures():
    m = open_match()
    s = m.board
    p = (2,6)
    s.tiles[p].lit = True
    s.tiles[p].face = "Shrine"
    s.stats["Strength"] = 3
    s.figures.update({"Poltergeist A":p, "Poltergeist B":p, "Egg":p, "Wraith":p})
    s.tokens[p] = Counter(Treasure=2, Blood=1)
    take(m, "Crusade", "C7")
    assert {a.value for a in m.options() if a.type == "Choose opponent"} == {"Poltergeist A","Poltergeist B"}
    for n in ("Poltergeist B","Poltergeist A","Egg"):
        take(m,"Choose opponent",n)
        take(m,"Resolve encounter",n)
    assert s.stats["Grit"] == 11 and s.stats["Light"] == 3
    take(m,"Gain Fury")
    for decision in ("Keep treasure","Box for 5 Grit"):
        assert m.covered and m.observe()["role"] == "manor" and "hand" not in m.observe()
        take(m,"Begin turn")
        assert m.observe()["hand"] == []
        offer = next(iter(m.options()))
        with pytest.raises(ValueError):
            m.act("paladin",offer)
        take(m,offer.type,offer.value)
        take(m,"Begin turn")
        take(m,decision,offer.value)
    assert s.stats["Grit"] == 16
    favor = next(a for a in m.options() if a.type == "Keep favor")
    take(m,favor.type,favor.value)
    assert len(m.paladin_cards.played) == 4 and s.phase == "choose"


def test_staying_does_not_force_retreat_or_repeat_attacks():
    m = open_match()
    p = m.board.figures["Paladin"]
    m.board.figures["Poltergeist"] = p
    take(m,"Crusade","D7")
    assert Action("Finish combat") in m.options()
    take(m,"Choose opponent","Poltergeist")
    take(m,"Resolve encounter","Poltergeist")
    assert m.board.figures["Paladin"] == p and m.board.phase == "choose"

def test_empty_treasure_deck_and_shrine_exchange_prepare():
    m = open_match()
    p = m.board.figures["Paladin"]
    m.board.tiles[p].tile_id = 'sheet-7-01'
    m.board.tiles[p].face = 'Shrine'
    m.board.tokens[p] = Counter(Treasure=2)
    m.crusade.treasures.clear()
    favor = m.crusade.favors.pop()
    m.board.hand.append(favor)
    take(m,"Crusade","D7")
    take(m,"Prepare")
    take(m,"Exchange favor",favor)
    keep = next(a for a in m.options() if a.type == "Keep favor")
    take(m,keep.type,keep.value)
    assert keep.value in m.paladin_cards.played
    assert m.board.stats["Grit"] == 10 and m.board.stats["Hero cubes"] == 2


def test_treasure_reshuffles_unoffered_card_but_keeps_boxed_card_out():
    m = open_match()
    p = m.board.figures["Paladin"]
    m.board.tokens[p] = Counter(Treasure=2)
    m.crusade.treasures[:] = ["Armor", "Halo"]
    take(m, "Crusade", "D7")
    take(m, "Begin turn")
    take(m, "Offer treasure", "Armor")
    take(m, "Begin turn")
    take(m, "Box for 5 Grit", "Armor")
    assert m.paladin_cards.box == ["Armor"]
    assert m.crusade.treasure_offer == ["Halo"]
    assert not m.crusade.treasure_discards
    take(m, "Begin turn")
    take(m, "Offer treasure", "Halo")
    take(m, "Begin turn")
    take(m, "Keep treasure", "Halo")
    assert m.board.stats["Grit"] == 5
    assert "Halo" in m.paladin_cards.played


def test_favor_exchange_can_draw_from_its_just_discarded_card():
    m = open_match()
    p = m.board.figures["Paladin"]
    m.board.tiles[p].tile_id = "sheet-7-01"
    m.board.tiles[p].face = "Shrine"
    m.crusade.favors[:] = ["Divination"]
    m.paladin_cards.played.add("Pathfinder")
    take(m, "Crusade", "D7")
    take(m, "Exchange favor", "Pathfinder")
    assert m.crusade.favor_offer == ["Divination", "Pathfinder"]
    take(m, "Keep favor", "Divination")
    assert m.crusade.discards == ["Pathfinder"]


def test_paladin_cannot_spend_hero_cubes_after_last_cube_on_sprint():
    m = open_match()
    p = m.board.figures["Paladin"]
    m.board.tiles[2, 6].lit = True
    m.board.stats["Hero cubes"] = 1
    take(m, "Start Sprint")
    take(m, "Sprint step", "C7")
    take(m, "Finish Sprint")
    assert m.board.stats["Hero cubes"] == 0
    assert not {"Prepare", "Crusade", "Start Sprint"} & {action.type for action in m.options()}
    before = m.observe()
    rng = m.crusade.rng.getstate()
    with pytest.raises(ValueError):
        m.act("paladin", Action("Crusade", "C7"))
    assert m.crusade.rng.getstate() == rng and m.observe() == before
    assert m.board.figures["Paladin"] != p


def test_spider_owns_placement_then_paladin_resumes():
    m = open_match()
    p = m.board.figures["Paladin"]
    m.board.figures["Giant Spider"] = p
    m.board.stats["Strength"] = 3
    take(m,"Crusade","D7")
    take(m,"Choose opponent","Giant Spider")
    take(m,"Resolve encounter","Giant Spider")
    assert m.observe()["role"] == "spider"
    take(m,"Begin turn")
    for i in range(4):
        action = next(iter(m.options()))
        take(m,action.type,action.value)
    assert m.observe()["role"] == "paladin" and m.covered
    take(m,"Begin turn")
    assert not m.covered and m.board.stats["Hero cubes"] == 2
    assert sum(n.startswith("Spiderling") for n in m.board.figures) == 4


def test_last_spider_figure_removed_on_winning_hit():
    m=open_match()
    p=m.board.figures["Paladin"]
    m.board.figures["Giant Spider"]=p
    m.players["spider"].stats["Spiderlings left"]=1
    m.board.stats["Strength"]=3
    take(m,"Crusade","D7")
    take(m,"Choose opponent","Giant Spider")
    take(m,"Resolve encounter","Giant Spider")
    assert m.winner=="paladin" and "Giant Spider" not in m.board.figures
