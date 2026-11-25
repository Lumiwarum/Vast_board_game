import json
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from vast.core.relay import RelayMatch
from vast.server import Table


@pytest.fixture
def relay_table():
    with Table(0, RelayMatch) as table:
        worker = Thread(target=table.serve_forever)
        worker.start()
        try:
            url = f"http://127.0.0.1:{table.server_port}/api/match"

            def request(path="", payload=None):
                data = None if payload is None else json.dumps(payload).encode()
                req = Request(url + path, data, {"Content-Type": "application/json"})
                with urlopen(req, timeout=3) as response:
                    return json.load(response)

            yield request
        finally:
            table.shutdown()
            worker.join()


@pytest.mark.parametrize("winner", ["paladin", "skeletons", "spider"])
def test_fresh_relay_victories(relay_table, winner):
    state = relay_table()
    assert "relays" not in state

    def play(name, target="", role=None):
        nonlocal state
        state = relay_table("/action", {
            "revision": state["revision"],
            "role": role or state["role"],
            "action": {"type": name, "value": target},
        })

    def advance_to(role):
        play("End turn")
        while state["role"] != role:
            assert "relays" not in state
            play("Begin turn")
            if state["role"] == "spider" and state["phase"] == "form":
                play("Choose form", "Giant Spider")
            play("End turn")
        play("Begin turn")

    play("Begin turn")
    if winner == "paladin":
        before = state
        for target, role in [("D6", "paladin"), ("D7", "spider")]:
            with pytest.raises(HTTPError) as error:
                play("Light relay", target, role)
            assert error.value.code == 400
            assert relay_table() == before
        play("Light relay", "D7")
        assert state["relays"]["D7"] == ["Lanterns"]
        after = state
        state = relay_table("/undo", {"revision": state["revision"]})
        assert state["relays"] == before["relays"]
        play("Light relay", "D7")
        assert state["stats"] == after["stats"]
        play("Crusade", "D6")
        play("Light relay", "D6")
        advance_to("paladin")
        play("Crusade", "D5")
        play("Light relay", "D5")
    elif winner == "skeletons":
        play("Crusade", "D6")
        advance_to("skeletons")
        before = state
        with pytest.raises(HTTPError) as error:
            play("Open bone passage", "D6")
        assert error.value.code == 400
        assert relay_table() == before
        for target in ("D7", "D5", "D6"):
            play("Open bone passage", target)
            play("Bind relay", target)
            if target == "D7":
                advance_to("paladin")
                play("Crusade", "D7")
                advance_to("skeletons")
            elif target == "D5":
                advance_to("skeletons")
    else:
        advance_to("spider")
        play("Finish Terror phase")
        play("Move Giant Spider", "D5")
        play("Spin tether", "D5")
        play("Move Giant Spider", "D6")
        with pytest.raises(HTTPError) as error:
            play("Spin tether", "D6")
        assert error.value.code == 400
        advance_to("spider")
        play("Choose form", "Giant Spider")
        play("Finish Terror phase")
        play("Spin tether", "D6")
        play("Move Giant Spider", "D7")
        play("Spin tether", "D7")

    assert state["winner"] == winner
    assert state["actions"] == []
    reset = relay_table("/reset", {"revision": state["revision"]})
    assert reset["build"] == "relay-objectives"
    assert reset["covered"] and not reset["winner"]
