from vast.core.match import Match
from vast.core.state import Action,Tile

def test_sprint_interrupt_and_magic_mace():
    m=Match()
    m.act("paladin",Action("Begin turn"))
    s=m.board
    s.tiles[(2,6)]=Tile("Blood",True,tile_id="sheet-3-04")
    m.paladin_cards.played.update({"Winged Boots","Magic Mace"})
    m.act("paladin",Action("Start Sprint"))
    m.act("paladin",Action("Sprint step","C7"))
    m.act("paladin",Action("Prepare"))
    assert m.paladin_cards.sprint==3 and s.stats["Hero cubes"]==1
    m.act("paladin",Action("Finish Sprint"))
    s.tiles[(2,6)].walls="N"
    m.act("paladin",Action("Magic Mace breach","N"))
    assert s.tiles[(2,6)].walls==""
    assert not any(a.type=="Magic Mace breach" for a in m.options())

def test_armor_interrupt_preserves_turn():
    m=Match()
    m.act("paladin",Action("Begin turn"))
    m.act("paladin",Action("End turn"))
    m.paladin_cards.played.add("Armor")
    m.paladin_cards.damage=1
    m.covered=True
    m.act("paladin",Action("Begin turn"))
    m.act("paladin",Action("Use Armor"))
    assert m.role=="skeletons" and m.covered
    assert m.players["paladin"].stats["Health"]==7
    assert "Armor" in m.paladin_cards.box

def test_divination_resolves_without_grit():
    m=Match()
    m.act("paladin",Action("Begin turn"))
    m.paladin_cards.played.add("Divination")
    m.board.stats["Light"]=1
    m.act("paladin",Action("Divination","C7"))
    m.act("paladin",Action("Rotate Divination","90"))
    assert m.board.tiles[(2,6)].lit
    assert m.board.stats["Grit"]==0 and m.board.stats["Light"]==0

def test_sprint_rejects_dark_and_force_wall_destinations():
    from vast.core.state import Tile
    m=Match()
    m.act("paladin",Action("Begin turn"))
    assert Action("Start Sprint") not in m.options()
    m.board.tiles[(2,6)].lit=True
    m.act("paladin",Action("Start Sprint"))
    assert Action("Sprint step","E7") not in m.options()
    assert Action("Sprint step","C7") in m.options()
    m.board.forces.add(((2,6),(3,6)))
    assert Action("Sprint step","C7") not in m.options()

def test_offered_card_text_only_visible_after_handoff():
    from collections import Counter
    m=Match()
    m.act("paladin",Action("Begin turn"))
    m.board.tokens[(3,6)]=Counter(Treasure=1)
    m.act("paladin",Action("Crusade","D7"))
    assert "offeredCards" not in m.observe()
    m.act("manor",Action("Begin turn"))
    offers=m.observe()["offeredCards"]
    assert len(offers)==2 and all(c["instruction"] for c in offers.values())
    chosen=next(iter(offers))
    m.act("manor",Action("Offer treasure",chosen))
    m.act("paladin",Action("Begin turn"))
    assert list(m.observe()["offeredCards"])==[chosen]
