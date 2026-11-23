from copy import deepcopy

import pytest

from vast.core import endgames, practice
from vast.core.practice import TITLES, fixture, legal, step
from vast.core.practice_export import graph, public_node
from vast.core.state import Action


def take(s, action, value=""):
    return step(s, Action(action, value), s.role)


@pytest.mark.parametrize("role", TITLES)
@pytest.mark.parametrize("victory", [False, True])
def test_entire_offline_graph_matches_engine(role, victory):
    rules = endgames if victory else practice
    data = graph(role, victory)["states"]
    visited = set()

    def walk(index, position):
        if index in visited:
            return
        visited.add(index)
        node = data[index]
        observed = public_node(position)
        assert {k: v for k, v in node.items() if k != "actions"} == {
            k: v for k, v in observed.items() if k != "actions"
        }
        assert all(n >= 0 for n in node["stats"].values())
        assert all(n > 0 for cell in node["markers"].values() for n in cell.values())
        actions = rules.legal(position)
        assert len(actions) == len(set(actions))
        assert bool(actions) == (position.phase not in ("done", "won"))
        assert [Action(edge["type"], edge["value"]) for edge in node["actions"]] == actions
        for edge, action in zip(node["actions"], actions, strict=True):
            prior = deepcopy(position)
            result = rules.step(position, action, role)
            assert position == prior
            assert result.log[len(position.log) :] == edge["events"]
            walk(edge["next"], result)

    walk(0, rules.fixture(role))
    assert visited == set(range(len(data)))


@pytest.mark.parametrize("role", TITLES)
def test_reject_illegal_and_wrong_owner_without_mutation(role):
    s = fixture(role)
    before = deepcopy(s)
    with pytest.raises(ValueError):
        step(s, Action("set resource", "999"), role)
    with pytest.raises(ValueError):
        step(s, legal(s)[0], "spectator")
    assert s == before


def test_paladin_sprint_and_crusade_have_different_targets():
    s = fixture("paladin")
    assert Action("Sprint", "E4") not in legal(s)
    assert take(s, "Crusade", "E4").stats["Grit"] == 3
    shrine = take(s, "Crusade", "C4")
    assert take(shrine, "Gain Light").stats["Light"] == 1
    assert take(shrine, "Gain Fury").stats["Fury"] == 1
    assert take(shrine, "Pass shrine").stats["Light"] == 0


def test_skeleton_pays_for_skulls_and_cannot_exceed_supply():
    s = take(take(fixture("skeletons"), "Casty", "D4"), "Casty", "F4")
    assert s.stats["Stability"] == 0
    assert not any(a.type in ("Casty", "Breach") for a in legal(s))
    looted = take(s, "Loot")
    assert looted.stats["Stability"] == 2
    assert looted.tokens[4, 3]["Treasure"] == 0


def test_spider_timing_and_chosen_discard():
    s = take(fixture("spider"), "Scare", "Webs")
    assert s.hand == ["Eyes", "Fangs"]
    assert s.stats["Terror"] == 4 and s.stats["Defense"] == 3
    assert all(a.type != "Scare" for a in legal(s))
    s = take(s, "Feed")
    assert s.stats["Blood"] == 0 and s.stats["Terror"] == 5
    assert legal(s) == [Action("Finish Terror phase")]


def test_manor_wall_allows_ethereal_crossing():
    s = take(fixture("manor"), "Place force wall", "D4-E4")
    assert s.forces == {((3, 3), (4, 3))}
    assert take(s, "Move Wraith", "E4").figures["Wraith"] == (4, 3)
    assert Action("Move Wraith", "A1") not in legal(s)


def test_warlock_syphon_network_and_sneak():
    s = fixture("warlock")
    assert take(s, "Syphon").stats == {"Magic cubes": 0, "Curses": 2}
    assert Action("Sneak", "E4") not in legal(s)
    assert Action("Sneak", "D2") in legal(s)
    assert Action("Conjure Treasure", "E5") not in legal(s)
    # A ghost previously outside the network is joined by the new treasure.
    s.figures["Poltergeist 3"] = (3, 1)
    del s.tokens[3, 2]
    after = take(s, "Conjure Treasure", "D3")
    assert after.tokens[3, 2]["Treasure"] == 1
    assert after.tokens[3, 2]["Curse"] == 3


@pytest.mark.parametrize(
    ("role", "action", "value"),
    [
        ("paladin", "Attack Spiderling", "D4"),
        ("skeletons", "Ranged Strike", "D4"),
        ("spider", "Escape", "South staircase"),
        ("manor", "Perform ritual", "E"),
        ("warlock", "Dominate", "E4"),
    ],
)
def test_declining_is_not_victory_and_winning_ends_decisions(role, action, value):
    s = endgames.fixture(role)
    win = endgames.step(s, Action(action, value), role)
    assert win.phase == "won" and endgames.legal(win) == []
    declined = endgames.step(s, endgames.legal(s)[0], role)
    assert declined.phase == "done"


def test_endgame_rules_reject_near_misses():
    spider = endgames.fixture("spider")
    spider.stats["Terror"] = 11
    assert Action("Escape", "South staircase") not in endgames.legal(spider)
    manor = endgames.fixture("manor")
    manor.figures["Paladin"] = (3, 3)
    assert endgames.legal(manor) == [Action("Pass ritual")]
    del manor.figures["Paladin"]
    manor.forces.add(((3, 3), (4, 3)))
    assert endgames.legal(manor) == [Action("Pass ritual")]
    warlock = endgames.fixture("warlock")
    warlock.tokens[2, 3]["Curse"] = 4
    assert Action("Dominate", "C4") not in endgames.legal(warlock)
    skeletons = endgames.fixture("skeletons")
    skeletons.tiles[2, 3].lit = False
    assert Action("Ranged Strike", "D4") not in endgames.legal(skeletons)
    paladin = endgames.fixture("paladin")
    paladin.stats["Strength"] = paladin.stats["Spider Defense"]
    assert endgames.step(paladin, Action("Attack Spiderling", "D4"), "paladin").phase == "done"


def test_shipped_browser_decisions_match_engine():
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    for file in (root / "play.html", root / "src/vast/ui/index.html"):
        page = file.read_text(encoding="utf-8")
        payload = page.split('id="faction-data">', 1)[1].split("</script>", 1)[0]
        compiled = json.loads(payload)
        for role in TITLES:
            assert compiled[role]["states"] == graph(role)["states"]
            assert compiled[role]["victory"] == graph(role, victory=True)
