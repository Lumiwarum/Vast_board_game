from collections import Counter

from vast.core.engine import ENCOUNTER, VastGame
from vast.core.state import Action
from vast.core.tile_faces import BY_ID, CATALOG, rotated


def test_source_inventory_and_wall_shapes():
    assert len(CATALOG) == len(BY_ID) == 51
    regular = [f for f in CATALOG if f.face not in {"Starting pit", "Armory"}]
    assert Counter(f.face for f in regular) == {
        "Pit": 12,
        "Blood": 12,
        "Poltergeist": 9,
        "Shrine": 6,
        "Treasure": 6,
    }
    assert Counter(f.walls for f in regular if f.face == "Treasure") == {"EW": 2, "SW": 2, "ESW": 2}
    for mask in ("", "W", "SW", "EW", "ESW"):
        assert rotated(rotated(mask, 90), 270) == mask
    assert rotated("EW", 90) == "NS"


def test_deck_identities_and_reveal_art():
    game = VastGame()
    identities = [t.tile_id for t in game.state.tiles.values() if t.tile_id] + game.stack
    assert len(identities) == len(set(identities)) == 50
    concealed = next(t for t in game.observe()["tiles"] if (t["x"], t["y"]) == ENCOUNTER)
    assert concealed["art"] == "sheet-back-dark.png" and concealed["walls"] == ""
    for angle in (0, 180):
        game.reset()
        game.step(Action("crusade", "W"))
        result = game.step(Action("orient", str(angle)))
        room = next(t for t in result["tiles"] if (t["x"], t["y"]) == ENCOUNTER)
        assert room["art"] == "sheet-5-14.png"
        assert room["walls"] == rotated(BY_ID["sheet-5-14"].walls, room["art_rotation"]) == "NS"
