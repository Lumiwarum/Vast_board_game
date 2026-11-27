"""A continuous five-seat late-game scenario using the existing rules resolvers."""
from collections import Counter
from dataclasses import asdict

from . import endgames, practice
from .practice import Position, address, boundary, point
from .state import Action, EDGES, OPPOSITE, Tile, at

ORDER = tuple(practice.TITLES)
SUPPLY_LIMITS = {
    "Treasure": 10, "Poltergeist": 9, "Force Wall": 6, "Breach": 8,
    "Light": 8, "Fury": 5, "Web": 10, "Blood": 15, "Egg": 3,
    "Cackling skulls": 2, "Curse": 20, "Pit": 4,
}


class ScenarioMatch:
    def __init__(self):
        self.round = 1
        self.seat = 0
        self.covered = True
        self.revision = 0
        self.winner = ""
        self.history = []
        self.setup()
        self.start()

    def setup(self):
        self.players = {role: practice.fixture(role) for role in ORDER}
        self.players["paladin"].stats.update(Health=1)
        self.players["spider"].stats.update(Terror=11)
        practice.update_dial(self.players["spider"])
        self.players["manor"].stats["Seals"] = 11
        self.players["manor"].hand = [endgames.RITUAL_CARD]
        self.players["warlock"].stats["Dominated pieces"] = 4
        tiles = {(x, 2): Tile("Hall", True) for x in range(7)}
        tiles.update({(x, y): Tile("Hall", True) for y in range(3, 7) for x in range(2, 5)})
        tiles[3, 6] = Tile("Entrance", True, "N")
        tiles[3, 4] = Tile("Pit", True)
        tiles[2, 4] = Tile("Shrine", True)
        tiles[4, 3] = Tile("Dark", False)
        self.board = Position("", "", tiles, {
            "Paladin": (2, 6), "Shooty": (2, 3), "Spiderling": (2, 5),
            "Wraith": (0, 2), "Warlock": (3, 4), "Poltergeist": (2, 5)
        }, {}, {(4, 4): Counter(Treasure=1, Curse=5), (3, 3): Counter(Web=6)})

    @property
    def role(self):
        return ORDER[self.seat]

    def start(self):
        s = self.players[self.role]
        s.figures, s.tokens, s.tiles, s.forces = (
            self.board.figures, self.board.tokens, self.board.tiles, self.board.forces
        )
        s.used.clear()
        s.log = []
        s.phase = {"paladin": "choose", "skeletons": "march", "spider": "form",
                   "manor": "walls", "warlock": "dominate"}[self.role]
        if self.role == "paladin":
            s.stats.update({"Hero cubes": 6, "Strength": 0, "Defense": 0})
        if self.role == "skeletons":
            s.stats.update({"Moves left": 5})
        if self.role == "manor":
            s.stats.update({"Wall allowance": 1, "Moves left": 3})
        if self.role == "warlock":
            s.stats["Magic cubes"] = 3
        self.board = s

    def moves(self, figure):
        s = self.board
        p = s.figures[figure]
        if p not in s.tiles:
            return []
        return [Action("Move", address(at(p, d))) for d in EDGES
                if practice.can_enter(s.tiles, p, d) and boundary(p, at(p, d)) not in s.forces]

    def options(self):
        s = self.board
        if self.winner:
            return {}
        if self.covered:
            return {Action("Begin turn"): "local"}
        choices = {}
        if s.phase in ("choose", "shrine", "terror", "walls", "wraith"):
            choices.update(dict.fromkeys(practice.legal(s), "practice"))
            if self.role == "paladin":
                for a in list(choices):
                    if a.type == "Crusade" and (not s.tiles[point(a.value)].lit or
                            boundary(s.figures["Paladin"], point(a.value)) in s.forces):
                        del choices[a]
            if self.role == "warlock" and "Poltergeist 3" in s.figures:
                choices = {a: v for a, v in choices.items() if a.type != "Summon Poltergeist"}
        elif s.phase in ("attack", "ritual", "dominate", "ranged"):
            choices.update(dict.fromkeys(endgames.legal(s), "endgame"))
        elif s.phase == "form":
            choices[Action("Keep form")] = "local"
            if "Spiderling" in s.figures:
                choices[Action("Become Giant Spider")] = "local"
        elif s.phase in ("march", "movement"):
            figure = "Shooty" if self.role == "skeletons" else self.spider_figure()
            choices.update(dict.fromkeys(self.moves(figure), "local"))
            if figure == "Spiderling":
                p = s.figures[figure]
                choices.update({Action("Move", address(at(p, d))): "local"
                                for d in EDGES if at(p, d) in s.tiles})
            if self.role == "skeletons":
                choices[Action("Finish moving")] = "local"
            elif figure == "Giant Spider":
                p = s.figures[figure]
                if p == (3, 6) and s.stats["Terror"] >= 12:
                    choices[Action("Escape", "South staircase")] = "endgame"
                if "crossed wall" not in s.used:
                    for d in EDGES:
                        if at(p, d) in s.tiles:
                            choices[Action("Move", address(at(p, d)))] = "local"
        if s.phase not in ("shrine", "attack"):
            choices[Action("End turn")] = "local"
        return choices

    def spider_figure(self):
        return "Giant Spider" if "Giant Spider" in self.board.figures else "Spiderling"

    def act(self, owner, action):
        if owner != self.role or action not in (choices := self.options()):
            raise ValueError("Unavailable action")
        self.revision += 1
        if action.type == "Begin turn":
            self.covered = False
            return
        s = self.board
        name = action.type
        self.history.append(f"{self.role.title()} - {name} {action.value}".rstrip())
        if name == "End turn":
            self.seat = (self.seat + 1) % len(ORDER)
            self.round += self.seat == 0
            self.covered = True
            self.start()
            return
        if choices[action] != "local":
            resolver = practice if choices[action] == "practice" else endgames
            previous_log_size = len(s.log)
            s = resolver.step(s, action, self.role)
            self.history.extend(s.log[previous_log_size + 1:])
            self.players[self.role] = self.board = s
        if name == "Ranged Strike":
            self.players["paladin"].stats["Health"] = s.stats["Paladin Health"]
        if s.phase == "won":
            self.winner = self.role
            return
        if self.role == "paladin":
            if name == "Crusade" and s.figures.get("Spiderling") == s.figures["Paladin"]:
                s.stats.update({"Spider Defense": self.players["spider"].stats["Defense"],
                                "Spiderlings left": 1})
                if s.phase == "shrine":
                    s.used.add("pending attack")
                else:
                    s.phase = "attack"
            elif "pending attack" in s.used:
                s.used.remove("pending attack")
                s.phase = "attack"
            if s.phase == "done" and s.stats["Hero cubes"] and name != "End actions":
                s.phase = "choose"
        elif self.role == "skeletons":
            if name == "Move":
                s.figures["Shooty"] = point(action.value)
                s.stats["Moves left"] -= 1
            if name == "Finish moving" or not s.stats["Moves left"] and s.phase == "march":
                s.phase = "ranged"
                p = self.players["paladin"].stats
                s.stats.update({"Paladin Defense": p["Defense"], "Paladin Health": p["Health"]})
        elif self.role == "spider":
            if name == "Become Giant Spider":
                s.figures["Giant Spider"] = s.figures.pop("Spiderling")
            if s.phase == "form":
                s.phase = "terror"
            if name == "Finish Terror phase":
                s.phase = "movement"
                s.stats["Moves left"] = 3 if self.spider_figure() == "Giant Spider" else 4
            if name == "Move":
                figure = self.spider_figure()
                if action not in self.moves(figure):
                    s.used.add("crossed wall")
                s.figures[figure] = point(action.value)
                s.stats["Moves left"] -= 1
                if not s.stats["Moves left"]:
                    s.phase = "done"
        elif self.role == "manor" and s.phase == "done" and name != "Pass ritual":
            s.phase = "ritual"
        elif self.role == "warlock":
            if name == "Decline domination" or s.stats["Magic cubes"] and name != "End actions":
                s.phase = "choose"

    def observe(self):
        data = {"round": self.round, "role": self.role, "revision": self.revision,
                "covered": self.covered, "winner": self.winner,
                "actions": [asdict(a) for a in self.options()]}
        if not self.covered:
            from .practice_export import public_node
            s = self.board
            state = public_node(s)
            state.pop("actions")
            data.update(state, history=self.history[-12:], rooms={
                address(p): tile.face if tile.lit else "Dark" for p, tile in s.tiles.items()
            })
        return data

class Match(ScenarioMatch):
    """Fresh hot-seat match. The finite examples continue to use ScenarioMatch."""

    def can_debug_next_turn(self):
        if self.covered or self.winner:
            return False
        choices = self.options()
        return Action("End turn") in choices or (
            self.role == "spider" and Action("Choose form", self.spider.form) in choices
        )

    def debug_next_turn(self, owner):
        if owner != self.role or not self.can_debug_next_turn():
            raise ValueError("Finish the current decision before advancing")
        original_seat = self.seat
        while True:
            if self.role == "spider" and self.board.phase == "form":
                self.act(self.role, Action("Choose form", self.spider.form))
            if self.role in ("manor", "warlock"):
                while Action("End turn") not in self.options():
                    choices = self.options()
                    advance = next((a for a in choices if a.type in {
                        "Place Wraith", "Place Warlock", "Start powers", "Skip power",
                        "Pass ritual", "Place Treasure", "Draw Rituals", "Discard Ritual",
                        "Assign extra curse",
                    }), None)
                    if advance is None:
                        raise ValueError("Finish the current decision before advancing")
                    self.act(self.role, advance)
            self.act(self.role, Action("End turn"))
            if self.seat == original_seat:
                return
            self.act(self.role, Action("Begin turn"))

    def setup(self):
        from .engine import VastGame

        from .tile_faces import WORKSHOP_ARMORIES

        opening = VastGame(armory_pool=WORKSHOP_ARMORIES)
        self.stack = opening.stack
        self.players = {r: practice.fixture(r) for r in ORDER}
        self.players["paladin"].stats.update(Health=7)
        spider = self.players["spider"]
        spider.stats.update(Terror=0, Blood=0, **{"Spiderlings left": 5})
        practice.update_dial(spider)
        self.players["manor"].stats["Seals"] = 0
        self.players["warlock"].stats["Dominated pieces"] = 0
        self.board = Position("", "", opening.state.tiles, {
            "Paladin": (3, 6), "Giant Spider": (3, 3),
        }, {})
        from .skeletons import Skeletons
        self.skeletons = Skeletons(self)
        from .crusade import Crusade
        self.crusade = Crusade(self, opening.rng)
        from .paladin_cards import PaladinCards
        self.paladin_cards = PaladinCards(self)
        from .spider import Spider
        self.spider = Spider(self)
        from .combat import Combat
        self.combat = Combat(self)
        from .manor import Manor
        self.manor = Manor(self)
        self.dominated_slots = {}
        self.skittish = ()

    def trigger_skittish(self, origin, destination):
        s = self.board
        if destination is None or origin == destination or destination != s.figures.get("Warlock"):
            return
        eligible = [p for p in practice.ALL_SPACES if practice.distance(destination, p) >= 2
                    and p != s.figures.get("Pillar of Light")
                    and (p not in s.tiles or not s.tiles[p].lit
                         or self.skeletons.is_pit(p))]
        if eligible:
            nearest = min(practice.distance(destination, p) for p in eligible)
            self.skittish = tuple(sorted(p for p in eligible
                                         if practice.distance(destination, p) == nearest))
            self.covered = True

    def decision_owner(self):
        if self.skittish:
            return "warlock"
        if self.combat.remaining:
            return "spider"
        if self.paladin_cards.damage:
            return "paladin"
        return self.crusade.owner if self.crusade.active else self.role

    def available(self, component):
        board = self.board
        if component in ("Poltergeist", "Egg"):
            used = sum(name.startswith(component) for name in board.figures)
            if component == "Egg":
                used += sum(tokens["Egg"] for tokens in board.tokens.values())
        elif component == "Force Wall":
            used = len(board.forces)
        elif component == "Breach":
            used = sum(count for tokens in board.tokens.values()
                       for name, count in tokens.items() if name.startswith("Breach "))
        else:
            used = sum(tokens[{"Light": "Lamp"}.get(component, component)]
                       for tokens in board.tokens.values())
        holder = {"Light": ("paladin", "Light"), "Fury": ("paladin", "Fury"),
                  "Blood": ("spider", "Blood"), "Curse": ("warlock", "Curses")}.get(component)
        if holder:
            role, stat = holder
            used += self.players[role].stats[stat]
        return max(0, SUPPLY_LIMITS[component] - used
                   - sum(piece["kind"] == component for piece in self.dominated_slots.values()))

    def gain(self, role, stat, amount=1):
        component = "Curse" if stat == "Curses" else stat
        self.players[role].stats[stat] += min(amount, self.available(component))

    def place_poltergeist(self, space):
        if not self.available("Poltergeist"):
            return
        name = "Poltergeist"
        index = 1
        occupied = self.board.figures.keys() | {piece["name"] for piece in self.dominated_slots.values()}
        while name in occupied:
            index += 1
            name = f"Poltergeist {index}"
        self.board.figures[name] = space

    def place_room_piece(self, space, face):
        if face == "Poltergeist":
            self.place_poltergeist(space)
        elif face in ("Treasure", "Blood") and self.available(face):
            self.board.tokens.setdefault(space, Counter())[face] += 1
            if face == "Blood":
                self.spider.hatch(space)

    def curse_pieces(self, space):
        s = self.board
        return ([f"Treasure {i + 1}" for i in range(s.tokens.get(space, Counter())["Treasure"])]
                + sorted(name for name, pos in s.figures.items()
                         if name.startswith("Poltergeist") and pos == space))

    def curse_count(self, space, piece):
        tokens = self.board.tokens.get(space, Counter())
        count = tokens["Curse on " + piece]
        if piece == self.curse_pieces(space)[0]:
            count += tokens["Curse"] - sum(n for k, n in tokens.items() if k.startswith("Curse on "))
        return count

    def add_curses(self, space, piece, count):
        if count:
            tokens = self.board.tokens.setdefault(space, Counter())
            tokens["Curse"] += count
            tokens["Curse on " + piece] += count

    def remove_cursed_piece(self, space, piece):
        s = self.board
        tokens = s.tokens.setdefault(space, Counter())
        count = self.curse_count(space, piece)
        tokens.pop("Curse on " + piece, None)
        tokens["Curse"] -= count
        if not tokens["Curse"]:
            tokens.pop("Curse")
        if count:
            stats = self.players["warlock"].stats
            stats["Spells"] = min(9, stats.get("Spells", 0) + 1)
        if piece.startswith("Treasure "):
            index = int(piece.split()[-1])
            for i in range(index, tokens["Treasure"]):
                next_count = tokens.pop(f"Curse on Treasure {i + 1}", 0)
                if next_count:
                    tokens[f"Curse on Treasure {i}"] = next_count
            tokens["Treasure"] -= 1
        else:
            del s.figures[piece]

    def piece_targets(self):
        for space in sorted(self.network()):
            pieces = self.curse_pieces(space)
            for piece in pieces:
                target = address(space) if len(pieces) == 1 else f"{address(space)} | {piece}"
                yield target, (space, piece)

    def remove_wall_markers(self, space):
        from .tile_faces import BY_ID, rotated

        s = self.board
        s.forces = {edge for edge in s.forces if space not in edge}
        for origin, tokens in s.tokens.items():
            for direction in EDGES:
                target = at(origin, direction)
                if space not in (origin, target) or not tokens.pop("Breach " + direction, 0):
                    continue
                for pos, edge in ((origin, direction), (target, OPPOSITE[direction])):
                    tile = s.tiles.get(pos)
                    if pos == space or tile is None:
                        continue
                    base = BY_ID[tile.tile_id].walls if tile.tile_id else "N" if tile.face == "Entrance" else ""
                    if edge in rotated(base, tile.art_rotation):
                        tile.walls = "".join(d for d in EDGES if d in tile.walls or d == edge)

    def start(self):
        super().start()
        s = self.board
        if self.role == "paladin":
            thresholds = practice.profile("paladin_warlock_profiles.json")["paladin"]["grit"]["gain_cube_at"]
            s.stats["Hero cubes"] = 3 + sum(s.stats["Grit"] >= n for n in thresholds)
            self.paladin_cards.start()
        elif self.role == "skeletons":
            self.skeletons.start()
        elif self.role == "spider":
            self.spider.start()
        elif self.role == "manor":
            self.manor.start()
        elif self.role == "warlock":
            s.stats["Magic cubes"] = 3 + len(self.dominated_slots.keys() & {2, 3})
            if "Warlock" not in s.figures:
                s.phase = "place warlock"
            else:
                self.distribute_curses()

    def distribute_curses(self):
        s = self.board
        targets = dict(self.piece_targets())
        self.curse_recipients = {}
        if targets:
            share, remainder = divmod(s.stats["Curses"], len(targets))
            for space, piece in targets.values():
                self.add_curses(space, piece, share)
            s.stats["Curses"] = remainder
            if remainder:
                self.curse_recipients = targets
                s.phase = "spread curses"

    def network(self):
        s = self.board
        pieces = {p for p, counts in s.tokens.items() if counts["Treasure"]}
        pieces.update(p for unit, p in s.figures.items() if unit.startswith("Poltergeist"))
        visited = set()
        frontier = {s.figures["Warlock"]}
        while frontier:
            new = {p for p in pieces - visited if any(
                p == q or practice.surrounding(p, q) for q in frontier)}
            visited.update(new)
            frontier = new
        return visited

    def options(self):
        s = self.board
        if self.skittish:
            if self.covered:
                return {Action("Begin turn"): "skittish"}
            return {Action("Flee", address(p)): "skittish" for p in self.skittish}
        if self.combat.remaining:
            return dict.fromkeys(self.combat.options(),"combat reaction")
        if self.paladin_cards.damage:
            return {Action("Begin turn"):"armor"} if self.covered else dict.fromkeys(self.paladin_cards.options(),"armor")
        if not self.covered and self.role=="paladin" and (self.paladin_cards.pending or self.paladin_cards.sprint):
            if self.crusade.active and self.crusade.favor_offer:
                return dict.fromkeys(self.crusade.options(),"crusade")
            return dict.fromkeys(self.paladin_cards.options(),"paladin card")
        if self.crusade.active and not self.winner:
            choices = dict.fromkeys(self.crusade.options(), "crusade")
            if not self.covered and self.crusade.owner=="paladin":
                choices.update(dict.fromkeys(self.paladin_cards.options(),"paladin card"))
            return choices
        if self.covered or self.winner:
            return super().options()
        if self.role == "skeletons":
            actions = self.skeletons.options()
            pillar=self.board.figures.get("Pillar of Light")
            return {a: "local" if a.type == "End turn" else "skeleton" for a in actions
                    if pillar is None or not (a.type in ("Move","Tunnel") and a.value==address(pillar))}
        if self.role == "spider":
            pillar=self.board.figures.get("Pillar of Light")
            return {a: "local" if a.type == "End turn" else "spider" for a in self.spider.options()
                    if pillar is None or not (a.type.startswith("Move ") and a.value==address(pillar))}
        if self.role == "manor":
            return {a: "local" if a.type == "End turn" else "manor" for a in self.manor.options()}
        if self.role == "warlock" and s.phase == "place warlock":
            return {Action("Place Warlock", address(p)): "match"
                    for p in sorted(s.tiles) if p not in s.figures.values()}
        if self.role == "warlock" and s.phase == "spread curses":
            return {Action("Assign extra curse", target): "match" for target in self.curse_recipients}
        if self.role == "warlock" and s.phase == "dominate":
            choices = {Action("Continue to magic actions"): "match", Action("End turn"): "local"}
            slots = practice.profile("paladin_warlock_profiles.json")["warlock"]["domination_slots"]
            for target, (p, piece) in self.piece_targets():
                count = self.curse_count(p, piece)
                for i, slot in enumerate(slots):
                    if i not in self.dominated_slots and count >= slot["minimum_curses"]:
                        choices[Action(f"Dominate (slot {i + 1})", target)] = "match"
            return choices
        choices = super().options()
        choices.pop(Action("End actions"), None)
        if self.role=="paladin":
            choices.update(dict.fromkeys(self.paladin_cards.options(),"paladin card"))
        if self.role=="warlock" and s.phase=="choose":
            steps=3 if 0 in self.dominated_slots else 2
            choices={a:r for a,r in choices.items()
                     if a.type not in ("Sneak", "Summon Poltergeist", "Conjure Treasure", "Syphon")}
            targets = {"Summon Poltergeist": "Poltergeist", "Conjure Treasure": "Treasure"}
            for action in practice.legal(s):
                if action.type in targets and self.available(targets[action.type]):
                    choices[action] = "match"
                elif action.type == "Syphon":
                    choices[action] = "match"
            origin=s.figures["Warlock"]
            for q in practice.ALL_SPACES:
                if practice.distance(origin,q)<=steps and (q not in s.tiles or not s.tiles[q].lit or self.skeletons.is_pit(q)) and s.figures.get("Pillar of Light")!=q:
                    choices[Action("Sneak",address(q))]="match"
        if self.role == "paladin" and s.phase == "choose":
            p = s.figures["Paladin"]
            for d in EDGES:
                q = at(p, d)
                if practice.can_enter(s.tiles, p, d) and not s.tiles[q].lit and boundary(p,q) not in s.forces:
                    choices[Action("Crusade", address(q))] = "match"
            for action in choices:
                if action.type == "Crusade":
                    if self.board.figures.get("Pillar of Light") != point(action.value):
                        choices[action] = "crusade"
            choices={a:r for a,r in choices.items() if a.type!="Sprint" and not (
                a.type=="Crusade" and (self.board.figures.get("Pillar of Light")==point(a.value) or boundary(p,point(a.value)) in s.forces))}
            if s.stats["Hero cubes"] <= 0:
                choices = {action: resolver for action, resolver in choices.items()
                           if action.type not in ("Prepare", "Crusade")}
            elif s.stats["Strength"] >= 4:
                choices.pop(Action("Prepare"), None)
        if self.role == "spider" and s.phase == "movement":
            p = s.figures["Giant Spider"]
            if "Webs" in s.hand:
                for d in EDGES:
                    q = at(p, d)
                    if q in s.tiles and s.tokens.get(q, Counter())["Web"] < 3 and sum(t["Web"] for t in s.tokens.values()) < 10:
                        choices[Action("Place web", address(q))] = "match"
        return choices

    def act(self, owner, action):
        if owner != self.decision_owner() or action not in (options := self.options()):
            raise ValueError("Unavailable action")
        self._apply_action(owner, action, options[action])
        while not self.covered and not self.winner:
            orientation = self.rotation_target()
            if orientation is None:
                break
            target, action_type = orientation
            legal = self.options()
            angles = [a for a in legal if a.type == action_type]
            if not angles:
                break
            masks = {frozenset(self.rotation_walls(target, action_type, a.value)) for a in angles}
            if len(angles) != 4 and len(masks) != 1:
                break
            selected = self.crusade.rng.choice(angles) if len(angles) == 4 else angles[0]
            self._apply_action(self.decision_owner(), selected, legal[selected])

    def rotation_target(self):
        if self.skittish:
            return None
        if self.paladin_cards.pending and self.paladin_cards.pending[0] != "Prayer Beads":
            kind, target = self.paladin_cards.pending
            return target, "Rotate " + kind
        if self.crusade.active and self.board.phase == "orient":
            return self.board.figures["Paladin"], "Orient room"
        if self.role == "spider" and self.spider.target is not None:
            return self.spider.target, "Orient revealed tile"
        if self.role == "manor":
            return self.manor.orientation()
        return None

    def rotation_walls(self, target, action_type, angle):
        from .tile_faces import BY_ID, rotated

        if action_type == "Orient Manor tile":
            return self.manor.facings(target)[int(angle)]
        tile = self.board.tiles[target]
        return rotated(BY_ID[tile.tile_id].walls if tile.tile_id else "N", int(angle))

    def _apply_action(self, owner, action, route):
        s = self.board
        name = action.type
        if route == "skittish":
            self.covered = name == "Flee"
            if self.covered:
                s.figures["Warlock"] = point(action.value)
                stats = self.players["warlock"].stats
                loss = 1 if 4 in self.dominated_slots else stats["Curses"] // 2
                stats["Curses"] = max(0, stats["Curses"] - loss)
                stats["Spells"] = min(9, stats.get("Spells", 0) + 1)
                self.skittish = ()
                self.history.append(f"Warlock - Flee {action.value}")
            self.revision += 1
            return
        if route == "combat reaction":
            self.combat.act(action)
            self.revision+=1
            return
        if route == "armor":
            if name=="Begin turn":self.covered=False
            else:self.paladin_cards.act(action)
            self.revision+=1
            return
        if route == "paladin card":
            self.paladin_cards.act(action)
            self.revision += 1
            self.history.append("Paladin - "+name+" "+action.value)
            return
        if route == "spider":
            self.revision += 1
            self.history.append(f"Spider - {name} {action.value}".rstrip())
            self.spider.act(action)
            return
        if route == "manor":
            self.manor.act(action)
            self.revision += 1
            self.history.append(f"Manor - {name} {action.value}".rstrip())
            return
        if name == "End turn" and self.role == "spider":
            self.spider.redraw()
        if route == "skeleton":
            self.revision += 1
            self.history.append(f"Skeletons - {name} {action.value}".rstrip())
            self.skeletons.act(action)
            return
        if name == "End turn" and self.role == "skeletons":
            s.stats["Stability"] = min(12, s.stats["Stability"] + 2)
        if route == "crusade":
            self.revision += 1
            if name != "Begin turn":
                self.history.append(f"{owner.title()} - {name} {action.value}".rstrip())
            if name == "Crusade":
                self.crusade.begin(point(action.value))
            else:
                self.crusade.act(action)
            return
        if route != "match":
            if name == "End turn" and self.role == "paladin" and "hit spider" not in s.used:
                self.gain("paladin", "Fury")
            super().act(owner, action)
            return
        self.revision += 1
        self.history.append(f"{owner.title()} - {name} {action.value}".rstrip())
        if name == "Place Warlock":
            s.figures["Warlock"] = point(action.value)
            s.phase = "dominate"
            self.distribute_curses()
        elif name == "Assign extra curse":
            space, piece = self.curse_recipients.pop(action.value)
            self.add_curses(space, piece, 1)
            s.stats["Curses"] -= 1
            if not s.stats["Curses"]:
                self.curse_recipients.clear()
                s.phase = "dominate"
        elif name == "Become Giant Spider":
            for unit in list(s.figures):
                if unit.startswith("Spiderling"):
                    del s.figures[unit]
            s.figures["Giant Spider"] = point(action.value)
            s.phase = "terror"
        elif name=="Sneak":
            s.figures["Warlock"]=point(action.value)
            s.stats["Magic cubes"]-=1
            s.phase="choose" if s.stats["Magic cubes"] else "done"
        elif name in ("Summon Poltergeist", "Conjure Treasure", "Syphon"):
            s.stats["Magic cubes"] -= 1
            if name == "Syphon":
                origin = s.figures["Warlock"]
                count = sum(practice.surrounding(origin, space) for unit, space in s.figures.items()
                            if not unit.startswith("Poltergeist"))
                self.gain("warlock", "Curses", count)
            else:
                space = point(action.value)
                if name == "Summon Poltergeist":
                    self.place_poltergeist(space)
                else:
                    tokens = s.tokens.setdefault(space, Counter())
                    tokens["Treasure"] += 1
                    self.add_curses(space, f"Treasure {tokens['Treasure']}",
                                    min(practice.network_ghosts(s), self.available("Curse")))
            s.phase = "choose" if s.stats["Magic cubes"] else "done"
        elif name == "Place web":
            s.tokens.setdefault(point(action.value), Counter())["Web"] += 1
            self.spider.discard_power("Webs")
        elif name.startswith("Dominate"):
            slot = int(name.split()[-1][:-1]) - 1
            p, target = dict(self.piece_targets())[action.value]
            if target.startswith("Treasure "):
                piece = {"kind": "Treasure", "name": "Treasure"}
            else:
                piece = {"kind": "Poltergeist", "name": target}
            self.remove_cursed_piece(p, target)
            self.dominated_slots[slot] = piece
            if slot in (2, 3):
                s.stats["Magic cubes"] += 1
            s.stats["Dominated pieces"] = len(self.dominated_slots)
            if len(self.dominated_slots) == 5:
                self.winner = self.role
        elif name == "Continue to magic actions":
            s.phase = "choose"

    def observe(self):
        from .tile_faces import public_art

        data = super().observe()
        data["mode"] = "prototype"
        data["build"] = "auto-equip-2026-11-25"
        data["role"] = self.decision_owner()
        if not self.covered:
            for markers in data["markers"].values():
                for name in tuple(markers):
                    if name.startswith("Curse on "):
                        del markers[name]
            if self.skittish:
                stats = self.players["warlock"].stats
                data.update(phase="skittish", hand=[], history=[],
                            stats={"Curses": stats["Curses"], "Spells": stats.get("Spells", 0)})
            elif self.crusade.active:
                c = self.crusade
                if c.owner != "paladin":
                    data.update(hand=[], stats={}, history=[])
                elif c.favor_offer:
                    data["phase"] = "Choose a favor"
                elif self.board.phase in ("combat", "attack"):
                    data["combat"] = {"strength": self.board.stats["Strength"] + c.bonus,
                                      "defenses": {n:c.defense(n) for n in c.targets()[0]},
                                      "selected": c.selected if self.board.phase == "attack" else ""}
            if data["role"]=="paladin":
                cards=self.paladin_cards
                visible = ["Armor"] if cards.damage else self.board.hand + sorted(cards.played)
                data["paladinCards"]={"played": [n for n in sorted(cards.played) if n in visible],
                    "cards":{n:cards.catalog[n] for n in visible if n in cards.catalog},
                    "favorDeck":len(self.crusade.favors),"treasureDeck":len(self.crusade.treasures)}
            if not self.skittish and self.crusade.active and self.crusade.owner in ("manor","paladin"):
                c=self.crusade
                names=c.treasure_offer+c.favor_offer
                data["offeredCards"]={n:self.paladin_cards.catalog[n] for n in names if n in self.paladin_cards.catalog}
            import json
            from pathlib import Path
            art_root = Path(__file__).resolve().parents[3] / "assets/private"

            def tile_art_file(fallback):
                workshop = "workshop-tile-" + fallback
                return workshop if (art_root / workshop).is_file() else fallback

            for key, filename in (("cardArt", "card-art.json"), ("pieceArt", "piece-art.json")):
                index = art_root / filename
                if index.is_file():
                    data[key] = json.loads(index.read_text(encoding="utf-8"))
            data["workshopMap"] = (art_root / "board-workshop.jpg").is_file()
            data["playerBoardArt"] = [
                name for name in (*ORDER, "sorcerer", "spiderlings")
                if (art_root / f"player-board-{name}.jpg").is_file()
            ]
            sk = self.skeletons
            data["figures"].update(sk.outside)
            data["grounds"] = sk.grounds
            if data["role"]=="spider" and self.role=="spider" and not self.crusade.active and not self.combat.remaining:
                data["spiderHand"]={c:self.board.hand.count(c) for c in set(self.board.hand)}
                if self.spider.pending_form:
                    data["spiderTransformation"] = self.spider.pending_form
            data["supplies"] = {name: self.available(name) for name in SUPPLY_LIMITS}
            data["dominatedSlots"] = [self.dominated_slots.get(i) for i in range(5)]
            if self.role == data["role"] == "manor":
                from .manor import TRACK_NAMES

                data["manorPlan"] = [
                    {"power": title, "omens": self.manor.omens[power], "portents": self.manor.portents[power],
                     "remaining": self.manor.remaining.get(power), "active": self.board.phase == power}
                    for power, title in TRACK_NAMES.items()
                ]
                data["unassignedOmens"] = 3 - sum(self.manor.omens.values())
                if self.manor.selected is not None:
                    data["manorSelectedTile"] = address(self.manor.selected)
                data["ritualHand"] = list(self.board.hand)
                data["ritualCards"] = {card: self.manor.catalog[card] for card in self.board.hand}
                if "cardArt" in data:
                    for i, name in enumerate(self.manor.catalog, 1):
                        art = data["cardArt"].get(f"Ritual {i}")
                        if art and name in data["ritualCards"]:
                            data["cardArt"][name] = art
            if self.role == data["role"] == "warlock":
                data["curseTargets"] = {
                    target: {"piece": piece, "curses": self.curse_count(space, piece)}
                    for target, (space, piece) in self.piece_targets()
                } if "Warlock" in self.board.figures else {}
                spells = practice.profile("warlock_actions.json")
                data["warlockCards"] = [card["name"] for card in spells
                                        if card["group"] == "Learned spells"]
            if self.role == data["role"] == "skeletons":
                data["march"] = {"active": sk.active, "command": sk.command,
                                 "order": sk.deployed() + ["Facedown"] * (5-len(sk.deployed())),
                                 "deployed": sk.deployed(),
                                 "deck": len(sk.deck), "equipped": sorted(sk.equipped),
                                 "abilities": {c["name"]:c for c in practice.profile("skeletons_actions.json") if c["group"]=="Ability" and c["name"] in sk.deployed()},
                                 "gearOwners": {n:c["group"].removesuffix(" gear") for n,c in sk.gear.items() if n in self.board.hand or n in sk.equipped},
                                 "cards": {n: sk.gear[n] for n in self.board.hand + sorted(sk.equipped)}}
            data["tileArt"] = {}
            for p, tile in self.board.tiles.items():
                art = public_art(tile)
                art["art"] = tile_art_file(art["art"])
                data["tileArt"][address(p)] = art
            orientation = self.rotation_target()
            if orientation and any(a["type"] == orientation[1] for a in data["actions"]):
                target, action_type = orientation
                tile = self.board.tiles[target]
                art = tile.tile_id + ".png" if tile.tile_id else "tile-entrance.png"
                data["orientation"] = {
                    "face": tile.face, "art": tile_art_file(art), "space": address(target),
                    "action": action_type,
                    "walls": {a["value"]: self.rotation_walls(target, action_type, a["value"])
                              for a in data["actions"] if a["type"] == action_type},
                }
            data["roomWalls"] = {address(p):t.walls for p,t in self.board.tiles.items() if t.walls}
        return data
