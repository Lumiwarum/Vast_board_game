from random import Random

import pytest

from vast.core.match import Match
from vast.core.state import Action
from vast.core.tile_faces import rotated

def test_spider_sees_exact_face_and_commits_rotation():
    m=Match()
    for _ in range(2):
        m.act(m.role,Action("Begin turn"))
        m.act(m.role,Action("End turn"))
    m.act(m.role,Action("Begin turn"))
    m.act("spider",Action("Finish Terror phase"))
    if "Eyes" not in m.board.hand:
        index = m.spider.deck.index("Eyes")
        m.board.hand[0], m.spider.deck[index] = m.spider.deck[index], m.board.hand[0]
    m.act("spider",Action("Cast Eyes","Eyes"))
    m.act("spider",Action("Reveal with Eyes","C4"))
    obs=m.observe()
    preview=obs["orientation"]
    assert preview["space"]=="C4" and preview["action"]=="Orient revealed tile"
    assert preview["art"].removeprefix("workshop-tile-")==m.board.tiles[(2,3)].tile_id+".png"
    assert obs["tileArt"]["C4"]["art"].removeprefix("workshop-tile-")=="sheet-back-dark.png"
    angle=next(iter(preview["walls"]))
    m.act("spider",Action(preview["action"],angle))
    assert m.board.tiles[(2,3)].lit
    assert m.board.tiles[(2,3)].walls==preview["walls"][angle]
    assert m.observe()["tileArt"]["C4"]["art"] == preview["art"]

def test_card_rotations_use_same_preview_contract():
    m=Match()
    m.act("paladin",Action("Begin turn"))
    m.paladin_cards.played.add("Divination")
    m.board.stats["Light"]=1
    m.board.tiles[(2, 6)].tile_id = "sheet-5-01"
    m.act("paladin",Action("Divination","C7"))
    preview=m.observe()["orientation"]
    assert preview["action"]=="Rotate Divination"
    assert preview["space"]=="C7" and preview["walls"]


@pytest.mark.parametrize("tile_id, legal_angles, walls", [
    ("sheet-5-02", [90], "NSW"),
    ("sheet-3-04", [0, 90, 180, 270], ""),
])
def test_crusade_commits_automatic_facings_from_legal_angles(tile_id, legal_angles, walls):
    match = Match()
    match.act("paladin", Action("Begin turn"))
    tile = match.board.tiles[(2, 6)]
    tile.tile_id = tile_id
    rng = match.crusade.rng
    expected_rng = Random()
    expected_rng.setstate(rng.getstate())
    expected = expected_rng.choice(legal_angles) if len(legal_angles) == 4 else legal_angles[0]

    match.act("paladin", Action("Crusade", "C7"))

    assert tile.lit and tile.walls == walls
    assert tile.art_rotation == expected
    assert "orientation" not in match.observe()
    assert not any(a.type == "Orient room" for a in match.options())
    before = match.observe()
    with pytest.raises(ValueError):
        match.act("paladin", Action("Orient room", str(expected)))
    assert match.observe() == before
    assert rng.getstate() == expected_rng.getstate()


def test_four_distinct_divination_facings_use_the_match_rng():
    match = Match()
    match.act("paladin", Action("Begin turn"))
    match.paladin_cards.played.add("Divination")
    match.board.stats["Light"] = 1
    tile = match.board.tiles[(2, 6)]
    tile.tile_id = "sheet-5-01"
    match.board.tiles[(3, 6)].walls = "NW"
    expected_rng = Random()
    expected_rng.setstate(match.crusade.rng.getstate())
    angle = expected_rng.choice([0, 90, 180, 270])

    match.act("paladin", Action("Divination", "C7"))

    assert tile.lit and tile.walls == rotated("W", angle)
    assert tile.art_rotation == angle
    assert "orientation" not in match.observe()
