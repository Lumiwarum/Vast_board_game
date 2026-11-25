import pytest

from vast.core.match import ScenarioMatch as Match, ORDER
from vast.core.state import Action


def take(m, name, target=""):
    m.act(m.role, Action(name, target))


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
