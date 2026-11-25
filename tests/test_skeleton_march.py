import pytest

from vast.core.match import Match
from vast.core.practice import boundary
from vast.core.state import Action, Tile


def take(m, name, value=""):
    m.act(m.role, Action(name, value))


def opening():
    m = Match()
    take(m,"Begin turn")
    take(m,"End turn")
    take(m,"Begin turn")
    return m


def test_shooty_strikes_visible_figures_at_the_correct_range():
    m = opening()
    sk = m.skeletons
    s = m.board
    sk.active = "Shooty"
    sk.place("Shooty", "D3")
    sk.place("Slashy", "E5")
    for y in range(2, 7):
        s.tiles[3, y] = Tile("Hall", True)
    s.figures.update({"Poltergeist 1": (3, 4), "Poltergeist 2": (3, 5),
                      "Poltergeist 3": (4, 3), "Giant Spider": (3, 3)})
    s.stats["Stability"] = 1
    strike = Action("Ranged Strike", "Poltergeist 1")
    assert strike not in m.options()
    s.stats["Stability"] = 2
    assert {a.value for a in m.options() if a.type == "Ranged Strike"} == {"Poltergeist 1"}
    sk.equipped.add("Longbow")
    assert {a.value for a in m.options() if a.type == "Ranged Strike"} == {
        "Poltergeist 1", "Poltergeist 2", "Paladin",
    }
    edge = boundary((3, 2), (3, 3))
    s.forces.add(edge)
    assert strike not in m.options()
    revision, rng = m.revision, sk.rng.getstate()
    with pytest.raises(ValueError):
        m.act("skeletons", strike)
    assert (m.revision, sk.rng.getstate(), s.stats["Stability"]) == (revision, rng, 2)
    s.forces.remove(edge)
    s.tiles[3, 3].walls = "N"
    assert strike not in m.options()
    s.tiles[3, 3].walls = ""
    s.tiles[3, 3].lit = False
    assert strike not in m.options()
    s.tiles[3, 3].lit = True
    m.act("skeletons", strike)
    assert "Poltergeist 1" not in s.figures
    assert s.figures["Shooty"] == (3, 2)
    assert s.stats["Stability"] == 0


def test_armory_draw_from_every_spawn_and_handoff():
    for roll in range(1,7):
        m = opening()
        sk = m.skeletons
        ground = next(g for g in sk.grounds if g["spawn"] == roll)
        unit = sk.active
        sk.place(unit, ground["id"])
        gate = ground["opening"]
        assert gate in sk.neighbors(ground["id"])
        take(m,"Move",gate)
        # Each numbered spawn has an Armory one further step inside its gate.
        dest = next(k for k in sk.neighbors(gate) if k in ("B2","F2","B6","F6"))
        take(m,"Move",dest)
        assert not m.board.tiles[m.board.figures[unit]].lit
        take(m,"Arm")
        assert len(sk.deck)==14 and len(sk.equipped)==1 and unit != sk.active
        assert not m.board.hand
        assert not any(a.type=="Equip gear" for a in m.options())
        take(m,"End turn")
        assert "march" not in m.observe()


def test_spawn_and_new_recruit_waits_for_next_round():
    m = opening()
    sk = m.skeletons
    assert len(sk.deployed()) == 2
    assert all(sk.position(u) in sk.ring for u in sk.deployed())
    take(m,"Finish activation")
    take(m,"Finish activation")
    assert Action("Summon Skeleton") not in m.options()
    m.board.stats["Stability"]=3
    reserve=sk.order[2]
    take(m,"Summon Skeleton")
    assert reserve in sk.outside and not sk.active and m.board.stats["Stability"]==0
    assert Action("Summon Skeleton") not in m.options()
    take(m,"End turn")
    assert m.players["skeletons"].stats["Stability"]==2
    unit=sk.order[1]
    sk.spawn(unit,True)
    assert sk.order[0]==unit and sk.position(unit) in sk.ring

def test_skeleton_hit_splits_spider_and_respawns_attacker():
    m=opening()
    sk=m.skeletons
    unit=sk.active
    sk.place(unit,"D4")
    m.board.figures["Giant Spider"]=(3,3)
    m.board.figures["Poltergeist"]=(3,3)
    for name,p in zip([n for n in sk.order if n!=unit],[(2,3),(4,3),(3,2),(3,4)]):
        sk.place(name,__import__("vast.core.practice",fromlist=["address"]).address(p))
    m.board.stats["Stability"]=8
    take(m,"Strike","Giant Spider")
    assert m.players["spider"].stats["Spiderlings left"]==4
    assert "Giant Spider" not in m.board.figures
    assert unit in sk.outside and sk.order[0]==unit
    assert m.observe()["role"]=="spider"
    m.act("spider",Action("Begin turn"))
    for _ in range(4):
        a=next(iter(m.options()))
        m.act("spider",a)
    assert not m.combat.remaining and m.covered
    assert sum(n.startswith("Spiderling") for n in m.board.figures)==4

def test_gear_for_reserve_keeps_march_identity_hidden():
    m=opening()
    sk=m.skeletons
    reserve=next(n for n in sk.order if n not in sk.deployed())
    gear=next(n for n,c in sk.gear.items() if c["group"]==reserve+" gear")
    sk.deck.remove(gear)
    sk.deck.append(gear)
    sk.place(sk.active,"B2")
    before=m.observe()["march"]["order"]
    assert before.count("Facedown")==3 and reserve not in before
    take(m,"Arm")
    obs=m.observe()
    assert obs["march"]["order"]==before
    assert obs["march"]["gearOwners"][gear]==reserve
    assert gear in obs["march"]["equipped"]
    assert reserve not in obs["figures"] and reserve not in obs["march"]["abilities"]
    sk.spawn(reserve)
    obs=m.observe()
    assert reserve in obs["march"]["order"]
    assert obs["march"]["gearOwners"][gear]==reserve
