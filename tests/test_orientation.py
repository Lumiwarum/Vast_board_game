from vast.core.match import Match
from vast.core.state import Action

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
    m.act("paladin",Action("Divination","C7"))
    preview=m.observe()["orientation"]
    assert preview["action"]=="Rotate Divination"
    assert preview["space"]=="C7" and preview["walls"]
