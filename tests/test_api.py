import json
import unittest
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from vast.server import Table


class TableTests(unittest.TestCase):
    def setUp(self):
        self.table = Table(0)
        self.thread = Thread(target=self.table.serve_forever, daemon=True)
        self.thread.start()
        self.url = f"http://127.0.0.1:{self.table.server_port}"

    def tearDown(self):
        self.table.shutdown()
        self.table.server_close()
        self.thread.join()

    def request(self, path, payload=None):
        data = None if payload is None else json.dumps(payload).encode()
        req = Request(self.url + path, data=data, headers={"Content-Type": "application/json"})
        with urlopen(req, timeout=3) as response:
            return json.load(response)

    def test_stale_retry_and_invalid_action_preserve_revision(self):
        start = self.request("/api/table")
        action = {"revision": start["revision"], "action": {"type": "crusade", "value": "W"}}
        after = self.request("/api/action", action)
        with self.assertRaises(HTTPError) as stale:
            self.request("/api/action", action)
        self.assertEqual(stale.exception.code, 409)
        with self.assertRaises(HTTPError) as invalid:
            self.request(
                "/api/action", {"revision": after["revision"], "action": {"type": "attack"}}
            )
        self.assertEqual(invalid.exception.code, 400)
        self.assertEqual(after, self.request("/api/table"))
        reset = self.request("/api/reset", {"revision": after["revision"]})
        self.assertEqual(reset["phase"], "approach")
        self.assertEqual(reset["revision"], 2)

    def test_round_one_prototype_runs_through_engine_api(self):
        state = self.request("/api/match")

        def act(name, value=""):
            nonlocal state
            action = {"type": name, "value": value}
            assert action in state["actions"]
            state = self.request("/api/match/action", {
                "revision": state["revision"], "role": state["role"], "action": action,
            })

        assert state["mode"] == "prototype"
        act("Begin turn")
        assert state["stats"]["Health"] == 7
        act("Crusade", "C7")
        assert state["phase"] == "orient" and state["orientation"]["face"] == "Poltergeist"
        assert all(a["type"] != "End turn" for a in state["actions"])
        act("Orient room", "90")
        act("Prepare")
        act("Prepare")
        act("Choose opponent", "Poltergeist")
        act("Resolve encounter", "Poltergeist")
        assert state["role"] == "paladin" and state["stats"]["Hero cubes"] == 0
        act("End turn")
        for role in ("skeletons", "spider", "manor", "warlock"):
            assert state["covered"] and state["role"] == role
            act("Begin turn")
            if role == "skeletons":
                for _ in range(2):
                    move = next(a for a in state["actions"] if a["type"] == "Move")
                    act("Move", move["value"])
            elif role == "spider":
                act("Finish Terror phase")
                act("Cast Webs", "Webs")
                act("Weave Web", "C4")
                act("Finish spell")
                act("Move Giant Spider", "C4")
            elif role == "manor":
                act("Skip walls")
                act("Move Wraith", "B4")
                act("Move Wraith", "C4")
            else:
                act("Continue to magic actions")
                act("Syphon")
                act("Syphon")
                assert state["stats"]["Magic cubes"] == 1
            assert state["role"] == role and not state["winner"]
            act("End turn")
        act("Begin turn")
        assert state["round"] == 2 and state["role"] == "paladin"
        assert state["stats"]["Hero cubes"] == 3
        assert state["figures"]["Paladin"] == "C7"
        assert state["markers"]["C4"]["Web"] == 1


    def test_undo_restores_resources_pending_choices_and_revision(self):
        state=self.request("/api/match")
        def action(name,value=""):
            nonlocal state
            state=self.request("/api/match/action",{"revision":state["revision"],"role":state["role"],"action":{"type":name,"value":value}})
        action("Begin turn")
        before=state
        action("Crusade","C7")
        revision=state["revision"]
        restored=self.request("/api/match/undo",{"revision":revision})
        assert restored["revision"]==revision+1
        for key in ("stats","figures","phase","actions"):
            assert restored[key]==before[key]
        state=restored
        action("Crusade","C7")
        action("Orient room","90")
        assert state["phase"]=="combat"
