"""Skeleton grounds, march order and equipment for the shared prototype."""
from collections import Counter
from random import Random

from . import practice
from .state import Action, EDGES, OPPOSITE, at
from .visibility import visible_spaces


class Skeletons:
    def __init__(self, game, rng=None):
        self.game = game
        self.rng = rng or Random()
        self.grounds = practice.profile("board_geometry.json")["grounds"]
        self.ring = [g["id"] for g in self.grounds]
        self.order = ["Shooty", "Casty", "Stabby", "Slashy", "Screamy"]
        self.rng.shuffle(self.order)
        self.outside = {}
        self.gear = {c["name"]: c for c in practice.profile("skeletons_actions.json")
                     if c["group"].endswith(" gear")}
        self.deck = list(self.gear)
        self.rng.shuffle(self.deck)
        self.equipped = set()
        self.active = ""
        for unit in self.order[:2]:
            self.spawn(unit)

    @property
    def s(self):
        return self.game.board

    def position(self, unit):
        return self.outside[unit] if unit in self.outside else practice.address(self.s.figures[unit])

    def place(self, unit, location):
        if location in self.ring:
            self.outside[unit] = location
            self.s.figures.pop(unit, None)
        else:
            self.outside.pop(unit, None)
            self.s.figures[unit] = practice.point(location)

    def spawn(self, unit, respawn=False):
        roll = self.rng.randint(1, 6)
        self.place(unit, next(g["id"] for g in self.grounds if g["spawn"] == roll))
        if respawn:
            self.order.remove(unit)
            self.order.insert(0, unit)
        self.game.history.append(f"{unit} rolled {roll} and appeared on Spawn {roll}.")

    def deployed(self):
        return [u for u in self.order if u in self.outside or u in self.s.figures]

    def neighbors(self, location):
        s = self.s
        if location in self.ring:
            i = self.ring.index(location)
            result = [self.ring[i-1], self.ring[(i+1) % len(self.ring)]]
            opening = self.grounds[i]["opening"]
            if opening and self.gate_open(opening, location):
                result.append(opening)
            return result
        p = practice.point(location)
        result = [g["id"] for g in self.grounds if g["opening"] == location
                  and self.gate_open(location,g["id"])]
        for d in EDGES:
            q = at(p,d)
            if q not in practice.ALL_SPACES or practice.boundary(p,q) in s.forces:
                continue
            if p in s.tiles and d in s.tiles[p].walls or q in s.tiles and OPPOSITE[d] in s.tiles[q].walls:
                continue
            result.append(practice.address(q))
        return result

    def gate_open(self, opening, ground):
        edge = ("N" if ground.startswith("N-") else "S" if ground.startswith("S-")
                else "W" if ground in ("NW","SW") else "E")
        tile = self.s.tiles.get(practice.point(opening))
        return tile is None or edge not in tile.walls

    def start(self):
        s = self.s
        self.queue = self.deployed()
        self.command = ""
        self.screams = 0
        self.boost = False
        s.used.clear()
        for unit in self.queue:
            tile = s.tiles.get(s.figures.get(unit))
            if tile and tile.lit and not self.is_pit(s.figures.get(unit)) and not (
                unit == "Slashy" and "Helmet" in self.equipped):
                s.stats["Stability"] = max(0,s.stats["Stability"]-1)
        self.next()

    def next(self):
        self.command = ""
        self.forced = False
        self.active = self.queue.pop(0) if self.queue else ""
        self.s.phase = "march" if self.active else "summon"
        self.s.stats["Moves left"] = (5 + int(self.active=="Stabby" and "Leather Boots" in self.equipped)
                                      if self.active else 0)
        self.runestone = Counter({p: tokens["Cackling skulls"] for p, tokens in self.s.tokens.items()
                                 if tokens["Cackling skulls"]}) if (
                                     self.active == "Casty" and "Runestone" in self.equipped) else Counter()

    def strike_targets(self):
        return ((name, space) for name, space in self.s.figures.items()
                if name in ("Paladin", "Giant Spider", "Sorcerer")
                or name.startswith(("Spiderling", "Egg", "Poltergeist")))

    def ranged_targets(self, unit):
        p = self.s.figures.get(unit)
        maximum = 4 if unit == "Shooty" and "Longbow" in self.equipped else 2
        visible = visible_spaces(self.s, p, max_range=maximum)
        return [name for name, space in self.strike_targets()
                if space in visible and practice.distance(p, space) >= 2]

    def is_pit(self, p):
        tile = self.s.tiles.get(p)
        return tile is not None and (tile.face in ("Starting pit", "Pit")
                                     or self.s.tokens.get(p, Counter())["Pit"])

    def skull_targets(self, location):
        if location in self.ring:
            return [practice.point(p) for p in self.neighbors(location) if p not in self.ring]
        p = practice.point(location)
        return [at(p, d) for d in EDGES if at(p, d) in practice.ALL_SPACES]

    def breach_targets(self, spaces):
        s = self.s
        for p in sorted(spaces):
            for d, opposite in OPPOSITE.items():
                q = at(p, d)
                if q not in practice.ALL_SPACES:
                    continue
                if (practice.boundary(p, q) in s.forces
                        or p in s.tiles and d in s.tiles[p].walls
                        or q in s.tiles and opposite in s.tiles[q].walls):
                    yield practice.address(p) + "-" + practice.address(q)

    def breach(self, value):
        s = self.s
        p, q = map(practice.point, value.split("-"))
        edge = practice.boundary(p, q)
        if edge in s.forces:
            s.forces.remove(edge)
            return
        d = next(d for d in EDGES if at(p, d) == q)
        s.tokens.setdefault(p, Counter())["Breach " + d] = 1
        if p in s.tiles:
            s.tiles[p].walls = s.tiles[p].walls.replace(d, "")
        else:
            self.game.manor.fill(p)
        if q in s.tiles:
            s.tiles[q].walls = s.tiles[q].walls.replace(OPPOSITE[d], "")
        else:
            self.game.manor.fill(q)

    def paladin_hit(self, damage):
        victim = self.game.players["paladin"].stats
        if "Armor" in self.game.paladin_cards.played:
            self.game.paladin_cards.damage = damage
            self.game.covered = True
        else:
            victim["Health"] = max(0, victim["Health"] - damage)
            if not victim["Health"]:
                self.game.winner = "skeletons"

    def options(self):
        s = self.s
        stability = s.stats["Stability"]
        unit = self.active
        acts = []
        if s.phase == "Stabby hit":
            acts = [Action("Pass Stabby")]
            if stability and not self.stabby_used:
                acts.append(Action("Use Stabby"))
            if stability and "Poison" in self.equipped:
                acts.append(Action("Use Poison"))
            return acts
        if not self.forced:
            acts.append(Action("End turn"))
        if s.phase == "summon":
            reserve = [u for u in self.order if u not in self.deployed()]
            if reserve and stability>=3:
                acts.append(Action("Summon Skeleton"))
            return acts
        if not unit:
            return acts
        moving = self.command or unit
        loc = self.position(moving)
        p = s.figures.get(moving)
        if s.phase=="march" and not self.forced:
            for dest in self.neighbors(loc):
                if self.command and dest in self.enemy_spaces():
                    continue
                acts.append(Action("Move",dest))
            acts.append(Action("Finish moving"))
        if self.command:
            return acts
        if not self.forced:
            acts.append(Action("Finish activation"))
            if unit=="Slashy" and not self.boost and stability:
                acts.append(Action("Strengthen Slashy"))
            if unit=="Casty" and stability and self.game.available("Cackling skulls"):
                acts.extend(Action("Casty",practice.address(q)) for q in self.skull_targets(loc))
            for source in sorted(self.runestone):
                acts.extend(Action("Runestone", practice.address(source) + "-" + practice.address(q))
                            for q in self.skull_targets(loc) if q != source)
            if unit == "Casty" and stability and "Ash Staff" in self.equipped:
                acts.extend(Action("Ash Staff", practice.address(q)) for q in self.skull_targets(loc)
                            if q in s.tiles and any(s.tokens.get(q, Counter())[t] for t in ("Web", "Lamp")))
            if p is not None and stability and (self.game.available("Breach") or s.forces):
                for target in self.breach_targets({p}):
                    a, b = map(practice.point, target.split("-"))
                    if self.game.available("Breach") or practice.boundary(a, b) in s.forces:
                        acts.append(Action("Breach", target))
            if unit == "Shooty" and stability and p in s.tiles:
                visible = visible_spaces(s, p)
                if "Bomb Bag" in self.equipped:
                    for target in self.breach_targets(visible):
                        a, b = map(practice.point, target.split("-"))
                        if self.game.available("Breach") or practice.boundary(a, b) in s.forces:
                            acts.append(Action("Bomb Bag breach", target))
                    if not s.tokens.get(p, Counter())["Pit"] and self.game.available("Pit"):
                        acts.append(Action("Bomb Bag Pit"))
                if "Blight Arrow" in self.equipped:
                    acts.extend(Action("Blight Arrow", d) for d in EDGES if self.arrow_targets(p, d))
            if unit=="Screamy" and stability and self.screams < 1+int("Banner" in self.equipped):
                nearby=set(self.neighbors(loc))|{loc}
                nearby.update(v for k in list(nearby) for v in self.neighbors(k))
                acts.extend(Action("Command Skeleton",u) for u in self.deployed()
                            if u!=unit and ("Horn" in self.equipped or self.position(u) in nearby))
            if self.is_pit(p):
                for dest in s.tiles:
                    target = practice.address(dest)
                    blocked = any(q==dest and n not in self.order for n,q in s.figures.items())
                    if dest!=p and self.is_pit(dest) and not blocked and not (
                        "Radiant Lamps" in self.game.paladin_cards.played and s.tokens.get(dest,Counter())["Lamp"]):
                        acts.append(Action("Tunnel",target))
            if p in s.tiles and s.tiles[p].face=="Armory" and self.deck:
                acts.append(Action("Arm"))
            if s.tokens.get(p,Counter())["Treasure"] and "Loot" not in s.used:
                acts.append(Action("Loot"))
        cost = 0 if unit=="Slashy" and "Great Axe" in self.equipped else 1
        if stability>=cost:
            acts.extend(Action("Strike", name) for name, space in self.strike_targets() if space == p)
        if unit=="Shooty" or unit=="Casty" and "Fetish" in self.equipped:
            if not self.forced and stability:
                acts.extend(Action("Ranged Strike", name) for name in self.ranged_targets(unit))
        if self.forced and not any(a.type=="Strike" for a in acts):
            acts.append(Action("Retreat"))
        return acts

    def enemy_spaces(self):
        return {practice.address(p) for n,p in self.s.figures.items()
                if n in ("Paladin","Giant Spider","Sorcerer") or n.startswith("Poltergeist")}

    def arrow_targets(self, p, direction):
        s = self.s
        visible = visible_spaces(s, p)
        targets = []
        while (p := at(p, direction)) in visible:
            if any(s.tokens.get(p, Counter())[kind] for kind in ("Web", "Lamp")):
                targets.append(p)
        return targets

    def move(self, dest):
        s = self.s
        unit = self.command or self.active
        previous = s.figures.get(unit)
        self.origin = self.position(unit)
        self.place(unit,dest)
        s.stats["Moves left"] -= 1
        p = s.figures.get(unit)
        tokens = s.tokens.get(p,Counter())
        stop = tokens["Web"] or tokens["Lamp"]
        for k in ("Web","Lamp","Blood"):
            if tokens[k]:
                tokens[k] -= 1
        self.forced = p is not None and any(q==p and (n in ("Paladin","Giant Spider","Sorcerer") or n.startswith("Poltergeist")) for n,q in s.figures.items())
        if stop or self.forced or not s.stats["Moves left"]:
            self.finish_move()
        self.game.trigger_skittish(previous, p)

    def finish_move(self):
        if self.command:
            self.command = ""
            self.s.stats["Moves left"] = self.saved_moves
            self.s.phase = self.saved_phase
        else:
            self.s.phase = "activation action"
            self.s.stats["Moves left"] = 0

    def act(self,action):
        name,v = action.type,action.value
        s = self.s
        stats = s.stats
        unit = self.active
        if name != "Runestone":
            self.runestone.clear()
        if name=="Move":
            self.move(v)
        elif name=="Finish moving":
            self.finish_move()
        elif name=="Finish activation":
            self.next()
        elif name=="Tunnel":
            previous = s.figures.get(unit)
            self.place(unit,v)
            p = s.figures[unit]
            tokens = s.tokens.get(p, Counter())
            for kind in ("Web", "Lamp", "Blood"):
                if tokens[kind]:
                    tokens[kind] -= 1
            self.game.trigger_skittish(previous, p)
            self.next()
        elif name == "Runestone":
            origin, target = map(practice.point, v.split("-"))
            self.runestone[origin] -= 1
            if not self.runestone[origin]:
                del self.runestone[origin]
            s.tokens[origin]["Cackling skulls"] -= 1
            s.tokens.setdefault(target, Counter())["Cackling skulls"] += 1
        elif name in ("Ash Staff", "Blight Arrow", "Breach", "Bomb Bag breach", "Bomb Bag Pit"):
            stats["Stability"] -= 1
            if name in ("Ash Staff", "Blight Arrow"):
                targets = [practice.point(v)] if name == "Ash Staff" else self.arrow_targets(s.figures[unit], v)
                for p in targets:
                    s.tokens[p].pop("Web", None)
                    s.tokens[p].pop("Lamp", None)
                return
            if name == "Bomb Bag Pit":
                s.tokens.setdefault(s.figures[unit], Counter())["Pit"] += 1
            else:
                self.breach(v)
            if name == "Breach":
                self.next()
        elif name=="Arm":
            card = self.deck.pop()
            self.equipped.add(card)
            self.game.history.append("Automatically equipped " + card + ".")
            self.next()
        elif name=="Summon Skeleton":
            stats["Stability"] -= 3
            self.spawn(next(u for u in self.order if u not in self.deployed()))
            s.phase = "done"
        elif name=="Strengthen Slashy":
            stats["Stability"] -= 1
            self.boost = True
        elif name=="Command Skeleton":
            stats["Stability"] -= 1
            self.screams += 1
            self.command = v
            self.saved_moves,self.saved_phase = stats["Moves left"],s.phase
            stats["Moves left"],s.phase = 5,"march"
        elif name=="Casty":
            stats["Stability"] -= 1
            s.tokens.setdefault(practice.point(v),Counter())["Cackling skulls"] += 1
        elif name=="Loot":
            space = s.figures[unit]
            self.game.remove_cursed_piece(space, "Treasure 1")
            stats["Stability"] = min(12, stats["Stability"] + 2)
            s.used.add("Loot")
            self.next()
        elif name=="Retreat":
            previous = s.figures.get(unit)
            self.place(unit,self.origin)
            self.game.trigger_skittish(previous, s.figures.get(unit))
            self.next()
        elif name in ("Strike","Ranged Strike"):
            ranged = name=="Ranged Strike"
            stats["Stability"] -= (1 if ranged else
                                   int(unit!="Slashy" or "Great Axe" not in self.equipped))
            p = s.figures[v]
            adjacent = {at(p,d) for d in EDGES}
            support = {s.figures[u] for u in self.deployed() if s.figures.get(u) in adjacent}
            support.update(q for q in adjacent if s.tokens.get(q,Counter())["Cackling skulls"])
            strength = 1+int(unit=="Slashy" and self.boost)+len(support)
            victim = self.game.players["paladin"].stats
            defense = victim["Defense"] if v=="Paladin" else (
                1 if v.startswith("Poltergeist") else
                1+s.tokens.get(p,Counter())["Blood"] if v.startswith("Egg") else
                self.game.players["spider"].stats["Defense"])
            hit = strength>defense
            if hit and v!="Paladin":
                if v.startswith("Poltergeist"):
                    self.game.remove_cursed_piece(p, v)
                elif v.startswith("Egg"):
                    del s.figures[v]
                    s.tokens.setdefault(p,Counter()).pop("Blood",None)
                else:
                    self.game.combat.hit_spider(v)
            elif hit and (unit != "Stabby" or not stats["Stability"]):
                self.paladin_hit(1)
            elif self.forced:
                previous = s.figures.get(unit)
                self.place(unit,self.origin)
                self.game.trigger_skittish(previous, s.figures.get(unit))
            if not ranged:
                self.spawn(unit,True)
            self.next()
            if hit and v=="Paladin" and unit=="Stabby" and stats["Stability"] and not self.game.winner:
                self.after_stab = s.phase
                self.stabby_used = False
                self.stabby_damage = 1
                s.phase = "Stabby hit"
        elif name=="Use Stabby":
            stats["Stability"] -= 1
            victim = self.game.players["paladin"].stats
            victim["Grit"] = max(0,victim["Grit"]-3*(1+int("Kukri" in self.equipped)))
            self.stabby_used = True
        elif name == "Use Poison":
            stats["Stability"] -= 1
            self.equipped.remove("Poison")
            self.stabby_damage += 1
        elif name=="Pass Stabby":
            s.phase = self.after_stab
            self.paladin_hit(self.stabby_damage)
