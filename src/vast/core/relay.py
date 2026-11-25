"""Original relay objectives for the live hot-seat table."""

from .match import Match
from .practice import address, point
from .state import Action, Tile
from .tile_faces import BY_ID


RELAYS = ((3, 4), (3, 5), (3, 6))
OBJECTIVES = {
    "paladin": ("Light relay", "Lanterns",
                "Light all three relays. Lighting costs one hero cube and raises Defense for this turn."),
    "skeletons": ("Bind relay", "Bone seals",
                  "Bind all three relays. Binding costs one Stability and returns the active Skeleton to the grounds. Once per turn, spend one Stability to open a passage from the grounds to a clear, unbound relay."),
    "spider": ("Spin tether", "Silk tethers",
               "Spin a tether at all three relays. Each tether costs one movement from a Spider figure on that relay."),
}
PASSAGE = "Open bone passage"


class RelayMatch(Match):
    """Three asymmetric races through a shared corridor."""

    def setup(self):
        super().setup()
        self.relay_marks = {role: set() for role in OBJECTIVES}
        self.board.tiles[RELAYS[-1]].walls = ""
        for space in RELAYS[:-1]:
            tile_id = next(ident for ident in self.stack if not BY_ID[ident].walls)
            self.stack.remove(tile_id)
            self.board.tiles[space] = Tile("Relay", True, tile_id=tile_id)

    def spider_movers(self, space):
        spider = self.spider
        return sorted(unit for unit, pos in spider.figures().items()
                      if pos == space and spider.moves.get(unit, 0)
                      and unit not in spider.finished_movers
                      and spider.active_mover in ("", unit))

    def options(self):
        choices = super().options()
        choices.pop(Action("Escape"), None)
        role = self.role
        if not choices or role not in OBJECTIVES or (
            self.covered or self.crusade.active or self.combat.remaining
            or self.paladin_cards.damage
        ):
            return choices

        s = self.board
        name, _, _ = OBJECTIVES[role]
        unmarked = set(RELAYS) - self.relay_marks[role]
        for space in sorted(unmarked):
            target = address(space)
            if role == "paladin":
                if (s.phase == "choose" and not self.paladin_cards.pending
                        and not self.paladin_cards.sprint
                        and s.stats["Hero cubes"] and s.figures["Paladin"] == space):
                    choices[Action(name, target)] = "relay"
            elif role == "skeletons":
                sk = self.skeletons
                if (s.phase not in ("march", "activation action") or not sk.active
                        or sk.forced or sk.command or s.stats["Stability"] < 1):
                    continue
                if s.figures.get(sk.active) == space:
                    choices[Action(name, target)] = "relay"
                if (s.phase == "march" and sk.active in sk.outside
                        and PASSAGE not in s.used and space not in s.figures.values()):
                    choices[Action(PASSAGE, target)] = "relay"
            elif (s.phase == "movement" and not self.spider.pending
                  and self.spider.target is None and self.spider_movers(space)):
                choices[Action(name, target)] = "relay"
        return choices

    def act(self, owner, action):
        if self.options().get(action) != "relay":
            super().act(owner, action)
            self.recover_defeated_piece()
            return
        if owner != self.role:
            raise ValueError("Unavailable action")

        s = self.board
        space = point(action.value)
        if action.type == PASSAGE:
            s.stats["Stability"] -= 1
            s.stats["Moves left"] = 0
            s.used.add(PASSAGE)
            self.skeletons.place(self.skeletons.active, action.value)
            s.phase = "activation action"
        else:
            if owner == "paladin":
                s.stats["Hero cubes"] -= 1
                s.stats["Defense"] += 1
                if not s.stats["Hero cubes"]:
                    s.phase = "done"
            elif owner == "skeletons":
                s.stats["Stability"] -= 1
                self.skeletons.place(self.skeletons.active, "S-right")
                self.skeletons.next()
            else:
                self.spider.spend_movement(self.spider_movers(space)[0])
            self.relay_marks[owner].add(space)
            if len(self.relay_marks[owner]) == len(RELAYS):
                self.winner = owner
        self.revision += 1
        self.history.append(f"{owner.title()} - {action.type} {action.value}")

    def recover_defeated_piece(self):
        if self.winner == "paladin":
            self.winner = ""
            self.players["spider"].stats["Spiderlings left"] = 5
            self.spider.form = "Giant Spider"
            refuge = (3, 3) if self.board.figures["Paladin"] != (3, 3) else (3, 6)
            self.board.figures["Giant Spider"] = refuge
            self.history.append(f"The Spider regroups at {address(refuge)} with a fresh brood.")
            if self.crusade.active:
                self.crusade.advance()
        elif self.winner == "skeletons":
            self.winner = ""
            self.players["paladin"].stats["Health"] = 4
            self.board.figures["Paladin"] = (3, 6)
            self.history.append("The Paladin regroups at D7 with 4 Health.")

    def observe(self):
        data = super().observe()
        data["build"] = "relay-objectives"
        if not data["covered"]:
            for space in RELAYS[:-1]:
                data["tileArt"].pop(address(space), None)
            data["relays"] = {
                address(space): [label for role, (_, label, _) in OBJECTIVES.items()
                                 if space in self.relay_marks[role]]
                for space in RELAYS
            }
            if data["role"] in OBJECTIVES:
                data["objective"] = OBJECTIVES[data["role"]][2]
        return data
