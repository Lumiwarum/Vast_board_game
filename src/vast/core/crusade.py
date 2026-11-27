"""Resolve a live Paladin Crusade one player decision at a time (retail pp. 5-7, 24)."""
from collections import Counter

from . import practice
from .decks import draw_cards
from .state import Action, EDGES, Tile, at
from .tile_faces import BY_ID, rotated

SKELETONS = {"Shooty", "Casty", "Slashy", "Stabby", "Screamy"}


class Crusade:
    def __init__(self, game, rng):
        self.game = game
        self.active = False
        self.owner = "paladin"
        self.rng = rng
        cards = practice.profile("paladin_actions.json")
        self.favors = [c["name"] for c in cards if c["group"] == "Favor cards"
                       and c["name"] not in ("Vigor", "Illuminate")]
        self.treasures = [c["name"] for c in cards if c["group"] == "Treasures"]
        rng.shuffle(self.favors)
        rng.shuffle(self.treasures)
        self.discards = []
        self.treasure_discards = []
        self.favor_names = set(self.favors)

    @property
    def s(self):
        return self.game.board

    @property
    def pos(self):
        return self.s.figures["Paladin"]

    def begin(self, destination):
        s = self.s
        self.active = True
        self.origin = self.pos
        self.attempted = set()
        self.selected = ""
        self.bonus = 0
        self.fire_brand = False
        self.favor_offer = []
        self.treasure_offer = []
        s.stats["Hero cubes"] -= 1
        s.figures["Paladin"] = destination
        if self.origin != destination:
            tokens = s.tokens.get(destination, Counter())
            for kind in ("Blood", "Web", "Cackling skulls"):
                if tokens[kind]:
                    tokens[kind] -= 1
        s.phase = "combat" if s.tiles[destination].lit else "orient"
        self.game.trigger_skittish(self.origin, destination)
        self.advance()

    def angles(self):
        tile = self.s.tiles[self.pos]
        entry = next((d for d in EDGES if at(self.pos, d) == self.origin), None)
        return {str(a): rotated(BY_ID[tile.tile_id].walls, a) for a in (0, 90, 180, 270)
                if entry is None or entry not in rotated(BY_ID[tile.tile_id].walls, a)}

    def defense(self, unit):
        s = self.s
        if unit in SKELETONS:
            return sum(s.figures.get(n) == self.pos for n in SKELETONS) + int(
                {"Slashy":"Shield","Screamy":"Pauldrons"}.get(unit) in self.game.skeletons.equipped)
        if unit.startswith("Poltergeist"):
            return 1
        if unit.startswith("Egg"):
            return 1 + s.tokens.get(self.pos, Counter())["Blood"]
        return self.game.players["spider"].stats["Defense"]

    def targets(self):
        units = [n for n, p in self.s.figures.items() if p == self.pos and (
            n in SKELETONS or n in ("Giant Spider", "Sorcerer")
            or n.startswith(("Poltergeist", "Egg", "Spiderling")))]
        if self.s.tokens.get(self.pos, Counter())["Egg"] and "Egg" not in units:
            units.append("Egg")
        remaining = [n for n in units if n not in self.attempted]
        priority = [n for n in remaining if not n.startswith(("Spiderling", "Egg"))]
        return priority or remaining, bool(priority and self.origin != self.pos)

    def draw_favors(self):
        self.favor_offer = draw_cards(self.favors, self.discards, self.rng, 3)

    def grit(self, amount, reason):
        stats = self.s.stats
        before = stats["Grit"]
        profile = practice.profile("paladin_warlock_profiles.json")["paladin"]
        stats["Grit"] = min(profile["limits"]["grit_max_verified"], before + amount)
        self.game.history.append(f"{reason}: +{stats['Grit'] - before} Grit ({before} to {stats['Grit']}).")
        track = profile["grit"]
        for threshold in track["gain_cube_at"]:
            if before < threshold <= stats["Grit"]:
                stats["Hero cubes"] += 1
                self.game.history.append("Grit threshold: gain an available hero cube.")
        if any(before < t <= stats["Grit"] for t in track["choose_favor_at"]):
            self.draw_favors()

    def advance(self):
        s = self.s
        while not self.favor_offer and not self.game.winner and not self.game.skittish:
            if s.phase == "combat" and not self.targets()[0]:
                s.phase = "shrine" if s.tiles[self.pos].face == "Shrine" else "treasures"
            elif s.phase == "treasures":
                tokens = s.tokens.get(self.pos, Counter())
                if tokens["Treasure"]:
                    self.game.remove_cursed_piece(self.pos, "Treasure 1")
                    self.treasure_offer = draw_cards(self.treasures, self.treasure_discards, self.rng, 2)
                    if self.treasure_offer:
                        s.phase = "offer treasure"
                        self.owner = "manor"
                        self.game.covered = True
                        return
                    self.grit(5, "Empty treasure deck")
                else:
                    self.active = False
                    s.phase = "choose" if s.stats["Hero cubes"] else "done"
                    return
            else:
                return

    def options(self):
        s = self.s
        if self.game.covered:
            return [Action("Begin turn")]
        if s.phase == "place spiderlings":
            return [Action("Place Spiderling", practice.address(at(self.chain_end, d)))
                    for d in EDGES if at(self.chain_end, d) in s.tiles]
        if self.favor_offer:
            acts = [Action("Keep favor", c) for c in self.favor_offer]
        elif s.phase == "orient":
            acts = [Action("Orient room", a) for a in self.angles()]
        elif s.phase == "combat":
            units, compulsory = self.targets()
            acts = [Action("Choose opponent", n) for n in units]
            if not compulsory:
                acts.append(Action("Finish combat"))
        elif s.phase == "attack":
            acts = [Action("Resolve encounter", self.selected)]
        elif s.phase == "shrine":
            acts = [Action(n) for n in ("Gain Fury", "Gain Light", "Pass shrine")]
            acts.extend(Action("Exchange favor", c) for c in set(s.hand)|self.game.paladin_cards.played if c in self.favor_names)
        elif s.phase == "offer treasure":
            return [Action("Offer treasure", c) for c in self.treasure_offer]
        else:
            acts = [Action(n, self.treasure_offer[0]) for n in ("Keep treasure", "Box for 5 Grit")]
        if s.stats["Hero cubes"] > 0 and s.stats["Strength"] < 4:
            acts.append(Action("Prepare"))
        if s.phase in ("combat","attack") and s.stats["Fury"]:
            acts.append(Action("Spend Fury for this Crusade"))
        return acts

    def reveal(self, angle):
        s = self.s
        p = self.pos
        tile = s.tiles[p]
        tile.walls = self.angles()[angle]
        tile.lit = True
        tile.rotation = tile.art_rotation = int(angle)
        for d in EDGES:
            q = at(p, d)
            if d not in tile.walls and q in practice.ALL_SPACES and q not in s.tiles and self.game.stack:
                ident = self.game.stack.pop()
                s.tiles[q] = Tile(BY_ID[ident].face, False, tile_id=ident)
        self.game.place_room_piece(p, tile.face)
        s.phase = "combat"
        self.grit(2, "Revealed " + tile.face)

    def strike(self):
        s = self.s
        n = self.selected
        strength = s.stats["Strength"] + self.bonus
        defense = self.defense(n)
        self.attempted.add(n)
        s.phase = "combat"
        hit = strength > defense
        self.game.history.append(f"{n}: Strength {strength} against Defense {defense}. " +
                                 ("Hit." if hit else "Miss."))
        if not hit:
            if self.origin != self.pos and not n.startswith(("Egg", "Spiderling")):
                previous = self.pos
                s.figures["Paladin"] = self.origin
                self.game.trigger_skittish(previous, self.origin)
                self.game.history.append("Retreated to " + practice.address(self.origin) + ".")
                s.phase = "shrine" if s.tiles[self.pos].face == "Shrine" else "treasures"
            return
        disdain = n in SKELETONS and "Disdain" in self.game.paladin_cards.played
        if not disdain:
            self.game.gain("paladin", "Light")
        if n.startswith("Poltergeist"):
            self.game.remove_cursed_piece(self.pos, n)
            self.grit(3, "Poltergeist defeated")
        elif n.startswith("Egg"):
            if n in s.figures:
                del s.figures[n]
            else:
                s.tokens[self.pos]["Egg"] -= 1
            s.tokens.setdefault(self.pos, Counter()).pop("Blood", None)
            self.grit(5, "Egg destroyed")
        elif n in SKELETONS:
            self.game.skeletons.spawn(n, respawn=True)
            if disdain:
                self.grit(3,"Disdain")
        else:
            spider = self.game.players["spider"]
            spider.stats["Spiderlings left"] = max(0,spider.stats["Spiderlings left"] - (2 if self.fire_brand else 1))
            self.fire_brand=False
            s.used.add("hit spider")
            if n.startswith("Spiderling"):
                del s.figures[n]
            elif spider.stats["Spiderlings left"]:
                del s.figures[n]
                self.game.spider.form = "Spiderlings"
                self.chain_end = self.pos
                self.to_place = spider.stats["Spiderlings left"]
                self.owner = "spider"
                self.game.covered = True
                s.phase = "place spiderlings"
            if not spider.stats["Spiderlings left"]:
                s.figures.pop(n,None)
                self.game.winner = "paladin"

    def act(self, action):
        s = self.s
        name, v = action.type, action.value
        if name == "Begin turn":
            self.game.covered = False
            self.advance()
            return
        if name == "Prepare":
            s.stats["Hero cubes"] -= 1
            s.stats["Strength"] += 1
            s.stats["Defense"] += 1
        elif name == "Spend Fury for this Crusade":
            self.bonus += 1
            s.stats["Fury"] -= 1
        elif name == "Orient room":
            self.reveal(v)
        elif name == "Choose opponent":
            self.selected = v
            s.phase = "attack"
        elif name == "Resolve encounter":
            self.strike()
        elif name == "Place Spiderling":
            self.chain_end = practice.point(v)
            ident=1
            while f"Spiderling {ident}" in s.figures:ident+=1
            s.figures[f"Spiderling {ident}"] = self.chain_end
            self.to_place -= 1
            if not self.to_place:
                self.owner = "paladin"
                self.game.covered = True
                s.phase = "combat"
                return
        elif name == "Finish combat":
            s.phase = "shrine" if s.tiles[self.pos].face == "Shrine" else "treasures"
        elif name in ("Gain Fury", "Gain Light", "Pass shrine", "Exchange favor"):
            if name == "Exchange favor":
                if v in s.hand:s.hand.remove(v)
                else:self.game.paladin_cards.played.remove(v)
                self.discards.append(v)
                self.draw_favors()
            if name in ("Gain Fury", "Gain Light"):
                stat = name.split()[1]
                self.game.gain("paladin", stat)
            s.phase = "treasures"
        elif name == "Keep favor":
            self.game.paladin_cards.played.add(v)
            self.discards.extend(c for c in self.favor_offer if c != v)
            self.favor_offer.clear()
        elif name == "Offer treasure":
            self.treasure_discards.extend(card for card in self.treasure_offer if card != v)
            self.treasure_offer = [v]
            self.owner = "paladin"
            self.game.covered = True
            s.phase = "collect treasure"
        elif name in ("Keep treasure", "Box for 5 Grit"):
            if name == "Keep treasure":
                self.game.paladin_cards.played.add(v)
            else:
                self.game.paladin_cards.box.append(v)
                if "Dedication" in self.game.paladin_cards.played:
                    self.game.gain("paladin", "Light", 2)
                    self.game.gain("paladin", "Fury", 2)
                else:
                    self.grit(5, "Treasure boxed")
            self.treasure_offer.clear()
            s.phase = "treasures"
        self.advance()
