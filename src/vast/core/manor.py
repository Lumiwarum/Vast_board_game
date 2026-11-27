"""Ordered power selection and tile decisions for the live Manor turn."""

from collections import Counter

from . import practice
from .decks import draw_cards
from .state import EDGES, OPPOSITE, Action, Tile, at
from .tile_faces import BY_ID, rotated

POWERS = {
    "reveal": "Reveal Tiles",
    "shift": "Shift 1 Tile",
    "swap": "Swap 2 Tiles",
    "walls": "Place Walls",
    "wraith": "Move Wraith",
}
ORDER = tuple(POWERS)
TRACK_NAMES = {**POWERS, "ritual_draw": "Place Treasures and Draw Rituals"}
PORTENTS = dict(zip(("NES", "EEN", "SEE", "EEE", "ENE", "WNW"),
                    ("reveal", "swap", "shift", "walls", "ritual_draw", "wraith"), strict=True))
GHOST_STEP = {"SEE": 1}


class Manor:
    def __init__(self, match):
        self.game = match
        self.tracks = practice.profile("board_geometry.json")["manor_tracks"]
        self.portents = Counter()
        self.catalog = {c["name"]: c for c in practice.profile("manor_actions.json")
                        if c["group"] == "Ritual cards"}
        self.deck = list(self.catalog)
        match.crusade.rng.shuffle(self.deck)
        self.discard = []
        self.completed = []
        match.players["manor"].hand = draw_cards(self.deck, self.discard, match.crusade.rng, 3)

    @property
    def board(self):
        return self.game.board

    def start(self):
        self.omens = Counter()
        self.remaining = {}
        self.selected = None
        self.orient = []
        self.reveal = None
        self.spooky = None
        self.vacated = None
        self.board.stats.pop("Wall allowance", None)
        self.board.stats.pop("Moves left", None)
        self.board.phase = "omen assignment"

    def allowance(self, power):
        track = "ritual_draw" if power == "treasures" else power
        return self.tracks[power][min(3, self.omens[track] + self.portents[track])]

    def ritual_path(self, card, angle):
        s = self.board
        start = s.figures["Wraith"]
        occupied = {p for unit, p in s.figures.items() if unit != "Wraith"}
        if not s.tiles[start].lit or start in occupied:
            return None
        path = [start]
        for edge in card.split(" · ")[1].split():
            edge = rotated(edge, angle)
            p = path[-1]
            q = at(p, edge)
            if (q not in s.tiles or not s.tiles[q].lit or q in occupied
                    or not practice.can_enter(s.tiles, p, edge)
                    or practice.boundary(p, q) in s.forces):
                return None
            path.append(q)
        return path

    def treasure_targets(self):
        s = self.board
        return [p for p, tile in sorted(s.tiles.items())
                if not tile.lit and p not in s.figures.values()
                and not any(count for name, count in s.tokens.get(p, {}).items()
                            if not name.startswith("Breach "))]

    def finish_powers(self):
        self.treasures_left = self.allowance("treasures")
        self.advance_finish()

    def advance_finish(self):
        s = self.board
        if self.treasures_left and self.game.available("Treasure") and self.treasure_targets():
            s.phase = "place treasures"
            return
        if self.allowance("ritual_draw") and (self.deck or self.discard):
            s.phase = "draw rituals"
        else:
            self.omens.clear()
            s.phase = "done"

    def advance(self, previous=None):
        index = ORDER.index(previous) + 1 if previous else 0
        self.board.phase = next((power for power in ORDER[index:] if self.remaining[power]), "ritual")
        self.selected = None

    def spend(self, power):
        self.remaining[power] = 0 if power in ("shift", "swap") else self.remaining[power] - 1
        if not self.remaining[power]:
            self.advance(power)

    def facings(self, space):
        tiles = self.board.tiles
        tile = tiles[space]
        base = BY_ID[tile.tile_id].walls if tile.tile_id else "N"
        angles = {angle: rotated(base, angle) for angle in (0, 90, 180, 270)}
        breaches = {edge for edge in EDGES if
                    self.board.tokens.get(space, {}).get("Breach " + edge)
                    or self.board.tokens.get(at(space, edge), {}).get("Breach " + OPPOSITE[edge])}
        if self.reveal == space and breaches:
            return {angle: "".join(edge for edge in walls if edge not in breaches)
                    for angle, walls in angles.items()}
        valid = {angle: walls for angle, walls in angles.items() if any(
            (neighbor := tiles.get(at(space, edge))) is not None and neighbor.lit
            and edge not in walls and OPPOSITE[edge] not in neighbor.walls for edge in EDGES
            if practice.boundary(space, at(space, edge)) not in self.board.forces
        )}
        return valid or angles

    def orientation(self):
        return (self.orient[0], "Orient Manor tile") if self.orient else None

    def destinations(self, power):
        s = self.board
        origin = self.selected
        within = {p for p in practice.ALL_SPACES
                  if 0 < practice.distance(origin, p) <= self.remaining[power]}
        if power == "swap" or len(s.tiles) == len(practice.ALL_SPACES):
            return within & s.tiles.keys()
        return {p for p in within - s.tiles.keys()
                if any(at(p, d) in s.tiles and at(p, d) != origin for d in EDGES)}

    def options(self):
        s = self.board
        phase = s.phase
        if self.orient:
            return [Action("Orient Manor tile", str(angle)) for angle in self.facings(self.orient[0])]
        if self.spooky is not None:
            empty = {p for p, tile in s.tiles.items() if tile.lit and p not in s.figures.values()
                     and not any(s.tokens.get(p, {}).values())}
            return [Action("Place revealed Poltergeist", practice.address(p))
                    for p in sorted(empty | {self.spooky})]
        if phase == "omen assignment":
            if "Wraith" not in s.figures:
                return [Action("Place Wraith", practice.address(p)) for p in sorted(s.tiles)
                        if p not in s.figures.values()]
            acts = [Action("Start powers")]
            if sum(self.omens.values()) < 3:
                acts.extend(Action("Assign Omen", name) for power, name in TRACK_NAMES.items()
                            if self.omens[power] + self.portents[power] < 3)
            acts.extend(Action("Return Omen", TRACK_NAMES[power]) for power in TRACK_NAMES if self.omens[power])
            return acts
        if phase == "ritual":
            return [Action("Pass ritual")] + [
                Action("Perform ritual", f"{card} | {angle}°")
                for card in s.hand for angle in (0, 90, 180, 270)
                if self.ritual_path(card, angle)]
        if phase == "place treasures":
            return [Action("Place Treasure", practice.address(p)) for p in self.treasure_targets()]
        if phase == "draw rituals":
            return [Action("Draw Rituals")]
        if phase == "discard rituals":
            return [Action("Discard Ritual", card) for card in s.hand]
        if phase == "done":
            return [Action("End turn")]
        acts = [Action("Skip power", POWERS[phase])]
        if phase == "reveal":
            acts.extend(Action("Reveal tile", practice.address(p)) for p, tile in sorted(s.tiles.items())
                        if not tile.lit)
        elif phase in ("shift", "swap"):
            if self.selected is None:
                acts.extend(Action("Select tile", practice.address(p)) for p in sorted(s.tiles))
            else:
                acts.append(Action("Cancel tile selection"))
                pair = phase == "swap" or len(s.tiles) == len(practice.ALL_SPACES)
                for p in sorted(self.destinations(phase)):
                    target = practice.address(p)
                    acts.append(Action("Swap tiles" if pair else "Shift tile", target))
                    if pair:
                        acts.append(Action("Rotate both tiles", target))
                if not pair and s.tiles[self.selected].lit:
                    acts.append(Action("Rotate selected tile"))
        elif phase == "walls" and self.game.available("Force Wall"):
            for p in sorted(s.tiles):
                for edge in ("E", "S"):
                    q = at(p, edge)
                    if practice.can_enter(s.tiles, p, edge) and practice.boundary(p, q) not in s.forces:
                        acts.append(Action("Place force wall", practice.address(p) + "-" + practice.address(q)))
        elif phase == "wraith":
            pillar = s.figures.get("Pillar of Light")
            acts.extend(Action("Move Wraith", practice.address(q)) for d in EDGES
                        if (q := at(s.figures["Wraith"], d)) in s.tiles and q != pillar)
        return acts

    def fill_openings(self, spaces):
        tiles = self.board.tiles
        for p in spaces:
            if not tiles[p].lit:
                continue
            for edge in EDGES:
                q = at(p, edge)
                if edge not in tiles[p].walls and q in practice.ALL_SPACES and q not in tiles:
                    self.fill(q)

    def fill(self, space):
        if self.game.stack:
            ident = self.game.stack.pop()
            self.board.tiles[space] = Tile(BY_ID[ident].face, False, tile_id=ident)

    def move_tiles(self, name, target):
        s = self.board
        origin = self.selected
        spaces = (origin,) if target is None else (origin, target)
        for p in spaces:
            self.game.remove_wall_markers(p)
        if name in ("Shift tile", "Swap tiles"):
            swapping = name == "Swap tiles"
            if swapping:
                s.tiles[origin], s.tiles[target] = s.tiles[target], s.tiles[origin]
                moved = {origin: target, target: origin}
                s.tokens[origin], s.tokens[target] = s.tokens.get(target, Counter()), s.tokens.get(origin, Counter())
            else:
                s.tiles[target] = s.tiles.pop(origin)
                s.tokens.setdefault(target, Counter()).update(s.tokens.pop(origin, Counter()))
                self.vacated = origin
                moved = {origin: target}
            warlock = s.figures.get("Warlock")
            carried_enemy = any(p == origin and figure not in ("Warlock", "Pillar of Light")
                                for figure, p in s.figures.items())
            for figure, p in s.figures.items():
                if p in moved:
                    s.figures[figure] = moved[p]
            if not swapping and carried_enemy and warlock == target:
                self.game.trigger_skittish(origin, target)
            spaces = (origin, target) if swapping else (target,)
        for p in spaces:
            tile = s.tiles[p]
            base = BY_ID[tile.tile_id].walls if tile.tile_id else "N"
            tile.walls = rotated(base, tile.art_rotation) if tile.lit else ""
        self.orient = [p for p in spaces if s.tiles[p].lit]
        self.reoriented = []
        self.selected = None
        if not self.orient:
            self.finish_orientations()

    def finish_orientations(self):
        s = self.board
        self.fill_openings(self.reoriented)
        if self.vacated is not None and self.vacated not in s.tiles:
            if any((tile := s.tiles.get(at(self.vacated, edge))) and tile.lit
                   and OPPOSITE[edge] not in tile.walls for edge in EDGES):
                self.fill(self.vacated)
        self.vacated = None
        if self.reveal is not None:
            p, self.reveal = self.reveal, None
            face = s.tiles[p].face
            if face == "Poltergeist" and self.game.available("Poltergeist"):
                self.spooky = p
                return
            self.game.place_room_piece(p, face)
        self.spend(s.phase)

    def act(self, action):
        s = self.board
        name, value = action.type, action.value
        if name == "Place Wraith":
            s.figures["Wraith"] = practice.point(value)
        elif name in ("Assign Omen", "Return Omen"):
            power = next(p for p, title in TRACK_NAMES.items() if title == value)
            self.omens[power] += 1 if name == "Assign Omen" else -1
        elif name == "Start powers":
            self.remaining = {power: self.allowance(power) for power in POWERS}
            self.advance()
        elif name == "Skip power":
            self.remaining[s.phase] = 0
            self.advance(s.phase)
        elif name == "Reveal tile":
            self.reveal = practice.point(value)
            self.orient = [self.reveal]
            self.reoriented = []
        elif name == "Orient Manor tile":
            p = self.orient.pop(0)
            tile = s.tiles[p]
            tile.walls = self.facings(p)[int(value)]
            tile.lit = True
            tile.rotation = tile.art_rotation = int(value)
            self.reoriented.append(p)
            if not self.orient:
                self.finish_orientations()
        elif name == "Place revealed Poltergeist":
            self.game.place_poltergeist(practice.point(value))
            self.spooky = None
            self.spend("reveal")
        elif name == "Select tile":
            self.selected = practice.point(value)
        elif name == "Cancel tile selection":
            self.selected = None
        elif name in ("Shift tile", "Swap tiles", "Rotate selected tile", "Rotate both tiles"):
            self.move_tiles(name, practice.point(value) if value else None)
        elif name == "Place force wall":
            a, b = map(practice.point, value.split("-"))
            s.forces.add(practice.boundary(a, b))
            self.spend("walls")
        elif name == "Move Wraith":
            origin = s.figures["Wraith"]
            target = practice.point(value)
            s.figures["Wraith"] = target
            self.spend("wraith")
            self.game.trigger_skittish(origin, target)
        elif name == "Pass ritual":
            self.finish_powers()
        elif name == "Perform ritual":
            card, facing = value.split(" | ")
            path = self.ritual_path(card, int(facing[:-1]))
            seals = int(card[0])
            pattern = card.split(" · ")[1].replace(" ", "")
            s.hand.remove(card)
            self.completed.append(card)
            s.figures["Wraith"] = path[-1]
            self.game.place_poltergeist(path[GHOST_STEP.get(pattern, 2 if seals == 1 else 3)])
            s.stats["Seals"] = min(14, s.stats["Seals"] + seals)
            if seals == 1:
                self.portents[PORTENTS[pattern]] += 1
            if s.stats["Seals"] == 14:
                self.game.winner = "manor"
            else:
                self.finish_powers()
        elif name == "Place Treasure":
            s.tokens.setdefault(practice.point(value), Counter())["Treasure"] += 1
            self.treasures_left -= 1
            self.advance_finish()
        elif name == "Draw Rituals":
            s.hand.extend(draw_cards(self.deck, self.discard, self.game.crusade.rng, self.allowance("ritual_draw")))
            if len(s.hand) > 5:
                s.phase = "discard rituals"
            else:
                self.omens.clear()
                s.phase = "done"
        elif name == "Discard Ritual":
            s.hand.remove(value)
            self.discard.append(value)
            if len(s.hand) == 5:
                self.omens.clear()
                s.phase = "done"
