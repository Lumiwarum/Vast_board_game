import unittest

from vast.core.engine import ENCOUNTER, ENTRANCE, Action, VastGame, can_enter
from vast.core.state import Tile


class EncounterTests(unittest.TestCase):
    def test_setup_p3(self):
        game = VastGame()
        self.assertEqual(len(game.state.tiles), 12)
        self.assertEqual(len(game.stack), 39)
        self.assertEqual(game.state.tiles[ENTRANCE].walls, "N")
        self.assertEqual(game.state.cubes, 3)

    def test_observations_hide_tiles_and_spectator_commands(self):
        game = VastGame()
        obs = game.observe()
        self.assertFalse(obs["actions"])
        self.assertFalse(any(t["face"] == "Poltergeist" for t in obs["tiles"]))
        self.assertNotIn("seed", obs)
        self.assertEqual(game.observe(), VastGame(seed=333).observe())
        self.assertEqual(game.legal_actions("spider"), [])

    def test_topology_checks_both_sides(self):
        tiles = {(0, 0): Tile("Entrance", True), (1, 0): Tile("Room", True, "W")}
        self.assertFalse(can_enter(tiles, (0, 0), "E"))
        self.assertFalse(can_enter(tiles, (1, 0), "W"))
        self.assertFalse(can_enter(tiles, (0, 0), "S"))

    def test_page_seven_example(self):
        game = VastGame()
        for a in (
            Action("crusade", "W"),
            Action("orient", "180"),
            Action("prepare"),
            Action("prepare"),
            Action("attack"),
        ):
            game.step(a)
        s = game.state
        self.assertEqual((s.grit, s.light, s.fury, s.cubes), (5, 1, 1, 0))
        self.assertEqual(s.position, ENCOUNTER)
        self.assertFalse(s.ghost)
        self.assertFalse(s.tiles[1, 6].lit)
        self.assertIsNone(game.current_decision_owner)
        self.assertIsNone(game.observe()["winner"])

    def test_reject_orientation_atomically_and_restore_mid_decision(self):
        game = VastGame(seed=8)
        game.step(Action("crusade", "W"))
        snapshot = game.snapshot()
        with self.assertRaises(ValueError):
            game.step(Action("orient", "90"))
        self.assertEqual(snapshot, game.snapshot())
        other = VastGame.restore(snapshot)
        for g in (game, other):
            g.step(Action("orient", "0"))
            g.step(Action("attack"))
        self.assertEqual(game.state, other.state)
        self.assertEqual(game.stack, other.stack)
        self.assertEqual(game.rng.getstate(), other.rng.getstate())

    def test_tie_retreats(self):
        game = VastGame()
        for a in (
            Action("prepare"),
            Action("crusade", "W"),
            Action("orient", "0"),
            Action("attack"),
        ):
            game.step(a)
        self.assertEqual(game.state.position, ENTRANCE)
        self.assertTrue(game.state.ghost)
        self.assertEqual((game.state.grit, game.state.light, game.state.fury), (2, 0, 0))
