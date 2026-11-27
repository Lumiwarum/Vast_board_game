import pytest
from collections import Counter
from vast.core.match import Match
from vast.core.state import Action


def test_power_redraw_cycles_through_twelve_physical_cards():
    m = Match()
    for _ in range(2):
        m.act(m.role, Action("Begin turn"))
        m.act(m.role, Action("End turn"))
    m.act("spider", Action("Begin turn"))
    sp = m.spider
    m.act("spider", Action("Finish Terror phase"))
    before = Counter(m.board.hand)
    with pytest.raises(ValueError):
        m.act("spider", Action("Cast Fangs", m.board.hand[0]))
    assert Counter(m.board.hand) == before and not sp.discard
    m.act("spider", Action("Cast Webs", "Webs"))
    with pytest.raises(ValueError):
        m.act("spider", Action("Finish spell"))
    m.act("spider", Action("Weave Web", "C4"))
    m.act("spider", Action("Weave Web", "C4"))
    assert sp.discard == ["Webs"]
    for _ in range(5):
        m.debug_next_turn("spider")
        m.act("spider", Action("Begin turn"))
        assert len(m.board.hand) == m.board.stats["Spirit"]
        assert Counter(sp.deck + sp.discard + m.board.hand) == {"Eyes": 4, "Fangs": 4, "Webs": 4}


def test_sorcerer_casts_webs_as_eyes_and_spends_the_webs_card():
    m = Match()
    for _ in range(2):
        m.act(m.role, Action("Begin turn"))
        m.act(m.role, Action("End turn"))
    m.act("spider", Action("Begin turn"))
    m.debug_next_turn("spider")
    m.act("spider", Action("Begin turn"))
    m.act("spider", Action("Choose form", "Sorcerer"))
    m.act("spider", Action("Finish Terror phase"))
    s = m.board
    if "Webs" not in s.hand:
        index = m.spider.deck.index("Webs")
        s.hand[0], m.spider.deck[index] = m.spider.deck[index], s.hand[0]
    assert Action("Cast Webs", "Webs") in m.options()
    assert Action("Cast Fangs", "Webs") not in m.options()
    count = s.hand.count("Webs")
    m.act("spider", Action("Cast Eyes", "Webs"))
    assert s.hand.count("Webs") == count - 1
    assert m.spider.discard[-1] == "Webs" and m.spider.pending == "Eyes"

def test_spiderling_route_blocks_casts_and_other_figures_until_finished():
    m=Match()
    for _ in range(2):
        m.act(m.role,Action("Begin turn"))
        m.act(m.role,Action("End turn"))
    m.act(m.role,Action("Begin turn"))
    sp=m.spider
    s=m.board
    del s.figures["Giant Spider"]
    s.figures.update({"Spiderling 1":(3,3),"Spiderling 2":(3,3)})
    sp.form="Spiderlings"
    m.act(m.role,Action("Finish Terror phase"))
    assert Action("Cast Webs","Webs") in m.options()
    m.act(m.role,Action("Move Spiderling 1","C4"))
    assert not any(a.type.startswith("Cast ") or a.type=="Move Spiderling 2" for a in m.options())
    revision=m.revision
    with pytest.raises(ValueError):
        m.act(m.role,Action("Cast Webs","Webs"))
    assert m.revision==revision and "Webs" in s.hand
    m.act(m.role,Action("Finish Spiderling movement"))
    assert Action("Cast Webs","Webs") in m.options()
    assert any(a.type=="Move Spiderling 2" for a in m.options())
    assert not any(a.type=="Move Spiderling 1" for a in m.options())

def test_keep_spiderlings_preserves_each_position():
    m=Match()
    for _ in range(2):
        m.act(m.role,Action("Begin turn"))
        m.act(m.role,Action("End turn"))
    m.act(m.role,Action("Begin turn"))
    s=m.board
    del s.figures["Giant Spider"]
    s.figures.update({"Spiderling 1":(3,3),"Spiderling 2":(4,3)})
    m.spider.form="Spiderlings"
    s.phase="form"
    before=dict(s.figures)
    m.act(m.role, Action("Choose form", "Spiderlings"))
    assert s.figures==before


@pytest.mark.parametrize("form", ["Giant Spider", "Sorcerer"])
def test_choose_spiderling_only_after_selecting_new_form(form):
    m = Match()
    for _ in range(2):
        m.act(m.role, Action("Begin turn"))
        m.act(m.role, Action("End turn"))
    m.act(m.role, Action("Begin turn"))
    m.board.phase = "form"
    origin = m.board.figures["Giant Spider"]
    m.act("spider", Action("Choose form", "Sorcerer"))
    assert m.spider.figures() == {"Sorcerer": origin}
    assert m.board.phase == "terror"
    m.board.phase = "form"
    m.act("spider", Action("Choose form", "Spiderlings"))
    assert len(m.spider.figures()) == m.board.stats["Spiderlings left"]
    assert set(m.spider.figures().values()) == {origin}
    m.board.figures["Spiderling 2"] = (4, 3)
    m.board.phase = "form"
    before = m.spider.figures()
    m.act("spider", Action("Choose form", form))
    assert m.spider.figures() == before
    assert m.observe()["spiderTransformation"] == form
    revision = m.revision
    for action in [Action("End turn"), Action("Choose Spiderling", "Spiderling 99")]:
        with pytest.raises(ValueError):
            m.act("spider", action)
        assert m.revision == revision and m.spider.figures() == before
    m.act("spider", Action("Choose Spiderling", "Spiderling 2"))
    assert m.spider.figures() == {form: (4, 3)}
    assert m.board.phase == "terror"
