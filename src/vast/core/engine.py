"""The Paladin encounter from rulebook pages 3 through 7."""

import json
import random
from dataclasses import asdict

from vast.content import manifest

from .state import EDGES, OPPOSITE, Action, Config, Event, Point, State, Tile, at
from .tile_faces import BY_ID, CATALOG, public_art, rotated

ENTRANCE = (3, 6)
ENCOUNTER = (2, 6)
ARMORIES = ((1, 1), (5, 1), (1, 5), (5, 5))


def can_enter(tiles: dict[Point, Tile], point: Point, edge: str) -> bool:
    target = tiles.get(at(point, edge))
    return (
        target is not None and edge not in tiles[point].walls and OPPOSITE[edge] not in target.walls
    )


class VastGame:
    def __init__(self, config: Config | None = None, seed: int = 42, *, armory_pool=None):
        self.config = config or Config()
        self.pack = manifest(self.config)
        self.seed = seed
        self.armory_pool = (tuple(f.id for f in CATALOG if f.face == "Armory")
                            if armory_pool is None else armory_pool)
        self.reset()

    def reset(self) -> None:
        # Reserve the two example tiles before shuffling the residual physical supply.
        self.rng = random.Random(self.seed)
        # Reserve the rug corridor and the three-wall treasure in the printed example.
        rug, treasure = "sheet-5-14", "sheet-5-02"
        self.stack = [
            f.id
            for f in CATALOG
            if f.face not in ("Armory", "Starting pit") and f.id not in (rug, treasure)
        ]
        self.rng.shuffle(self.stack)
        tiles = {
            ENTRANCE: Tile("Entrance", True, "N"),
            (3, 3): Tile("Starting pit", True, tile_id="sheet-1-01"),
        }
        armories = self.rng.sample(self.armory_pool, len(ARMORIES))
        tiles.update(
            {p: Tile("Armory", False, tile_id=i) for p, i in zip(ARMORIES, armories, strict=True)}
        )
        for p in ((3, 2), (2, 3), (4, 3), (3, 4), (4, 6)):
            tiles[p] = self.dark_draw()
        tiles[ENCOUNTER] = Tile("Poltergeist", False, tile_id=rug)
        self.stack.append(treasure)
        self.state = State(self.seed, tiles, ENTRANCE)
        self.state.events.append(Event("setup", "The Paladin enters the manor."))

    def dark_draw(self) -> Tile:
        face = BY_ID[self.stack.pop()]
        return Tile(face.face, False, tile_id=face.id)

    @property
    def current_decision_owner(self) -> str | None:
        return None if self.state.phase == "complete" else "paladin"

    def legal_actions(self, player: str) -> list[Action]:
        s = self.state
        if player != self.current_decision_owner:
            return []
        result = []
        if s.phase == "approach" and can_enter(s.tiles, s.position, "W") and s.cubes:
            result.append(Action("crusade", "W"))
        if s.phase in ("approach", "combat") and s.cubes and s.strength < 2:
            result.append(Action("prepare"))
        if s.phase == "orient":
            result.extend(Action("orient", str(angle)) for angle in (0, 180))
        if s.phase == "combat":
            result.append(Action("attack"))
        return sorted(result, key=lambda a: (a.type, a.value))

    def step(self, action: Action) -> dict:
        if action not in self.legal_actions("paladin"):
            raise ValueError("Action is unavailable at this decision.")
        s = self.state
        if action.type == "prepare":
            s.cubes -= 1
            s.strength += 1
            event = Event("prepare", "Prepared. Strength and Defense each rise by one.")
        elif action.type == "crusade":
            s.position = ENCOUNTER
            s.cubes -= 1
            s.tiles[ENCOUNTER].lit = True
            s.tiles[ENCOUNTER].art_rotation = 90
            s.tiles[ENCOUNTER].walls = rotated(BY_ID["sheet-5-14"].walls, 90)
            s.phase = "orient"
            event = Event("reveal", "A Poltergeist room! Choose its orientation.")
        elif action.type == "orient":
            room = s.tiles[ENCOUNTER]
            room.rotation = int(action.value)
            room.art_rotation = (90 + room.rotation) % 360
            assert room.tile_id is not None
            room.walls = rotated(BY_ID[room.tile_id].walls, room.art_rotation)
            for edge in EDGES:
                x, y = point = at(ENCOUNTER, edge)
                if (
                    edge not in room.walls
                    and point not in s.tiles
                    and 0 <= x < 7
                    and 0 <= y < 7
                    and self.stack
                ):
                    s.tiles[point] = self.dark_draw()
            s.grit += 2
            s.ghost = True
            s.phase = "combat"
            event = Event(
                "orient", "The corridor opens west. Gain 2 Grit and face the Poltergeist."
            )
        else:
            if s.strength > 1:
                s.ghost = False
                s.grit += 3
                s.light += 1
                event = Event("hit", "Poltergeist defeated. Gain 3 Grit and 1 Light.")
            else:
                s.position = ENTRANCE
                event = Event("miss", "The attack misses. Retreat to the Entrance.")
            s.phase = "complete"
            # Exhaustion ends the printed turn. With cubes left, truncate before the next decision.
            if not s.cubes:
                s.fury += 1
        s.history.append(action)
        s.events.append(event)
        if s.phase == "complete" and not s.cubes:
            s.events.append(Event("end", "End of the example turn. Gain 1 Fury."))
        return self.observe("paladin")

    def observe(self, player: str = "spectator") -> dict:
        if player not in ("spectator", *self.pack["roles"]):
            raise ValueError("Unknown observer")
        s = self.state
        return {
            "phase": s.phase,
            "owner": self.current_decision_owner,
            "round": 1,
            "position": s.position,
            "ghost": s.ghost,
            "cubes": s.cubes,
            "strength": s.strength,
            "defense": s.strength,
            "grit": s.grit,
            "fury": s.fury,
            "light": s.light,
            "health": 7,
            "truncated": s.phase == "complete",
            "winner": None,
            "tiles": [
                {
                    "x": x,
                    "y": y,
                    "lit": t.lit,
                    "face": t.face if t.lit else ("Armory" if (x, y) in ARMORIES else "Dark"),
                    "walls": t.walls,
                    "rotation": t.rotation,
                    **public_art(t),
                }
                for (x, y), t in sorted(s.tiles.items())
            ],
            "events": [asdict(e) for e in s.events],
            "actions": [asdict(a) for a in self.legal_actions(player)],
        }

    def snapshot(self) -> str:
        return json.dumps(
            {
                "schema": 1,
                "ruleset": self.pack["ruleset"],
                "config": asdict(self.config),
                "seed": self.seed,
                "actions": [asdict(a) for a in self.state.history],
            },
            sort_keys=True,
        )

    @classmethod
    def restore(cls, data: str) -> "VastGame":
        record = json.loads(data)
        game = cls(Config(**record["config"]), record["seed"])
        if record["schema"] != 1 or record["ruleset"] != game.pack["ruleset"]:
            raise ValueError("Unsupported snapshot version")
        for item in record["actions"]:
            game.step(Action(**item))
        return game
