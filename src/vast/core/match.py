"""A continuous five-seat late-game scenario using the existing rules resolvers."""
from collections import Counter
from dataclasses import asdict

from . import endgames, practice
from .practice import Position, address, boundary, point
from .state import Action, EDGES, OPPOSITE, Tile, at

ORDER = tuple(practice.TITLES)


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

    def setup(self):
        from .engine import VastGame

        opening = VastGame()
        self.stack = opening.stack
        self.players = {r: practice.fixture(r) for r in ORDER}
        self.players["paladin"].stats.update(Health=7)
        spider = self.players["spider"]
        spider.stats.update(Terror=0, Blood=0, **{"Spiderlings left": 5})
        practice.update_dial(spider)
        self.players["manor"].stats["Seals"] = 0
        self.players["warlock"].stats["Dominated pieces"] = 0
        self.board = Position("", "", opening.state.tiles, {
            "Paladin": (3, 6), "Giant Spider": (3, 3), "Wraith": (0, 3),
            "Warlock": (4, 3),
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
        self.filled_slots = set()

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
            s.hand = [endgames.RITUAL_CARD]
        elif self.role == "warlock":
            s.stats["Magic cubes"] = 3 + len(self.filled_slots & {2, 3})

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
        if self.role == "warlock" and s.phase == "dominate":
            choices = {Action("Continue to magic actions"): "match", Action("End turn"): "local"}
            slots = practice.profile("paladin_warlock_profiles.json")["warlock"]["domination_slots"]
            for p in self.network():
                count = s.tokens.get(p, Counter())["Curse"]
                for i, slot in enumerate(slots):
                    if i not in self.filled_slots and count >= slot["minimum_curses"]:
                        choices[Action(f"Dominate (slot {i + 1})", address(p))] = "match"
            return choices
        if s.phase == "ritual" and s.figures["Wraith"] not in s.tiles:
            return {Action("Pass ritual"): "match", Action("End turn"): "local"}
        choices = super().options()
        choices.pop(Action("End actions"), None)
        if self.role=="paladin":
            choices.update(dict.fromkeys(self.paladin_cards.options(),"paladin card"))
        if self.role=="warlock" and s.phase=="choose":
            steps=3 if 0 in self.filled_slots else 2
            choices={a:r for a,r in choices.items() if a.type!="Sneak"}
            origin=s.figures["Warlock"]
            for q in practice.ALL_SPACES:
                if practice.distance(origin,q)<=steps and (q not in s.tiles or not s.tiles[q].lit or s.tiles[q].face in ("Pit","Starting pit")) and s.figures.get("Pillar of Light")!=q:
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
            if s.stats["Strength"] >= 4:
                choices.pop(Action("Prepare"), None)
        if self.role == "spider" and s.phase == "movement":
            p = s.figures["Giant Spider"]
            if "Webs" in s.hand:
                for d in EDGES:
                    q = at(p, d)
                    if q in s.tiles and s.tokens.get(q, Counter())["Web"] < 3 and sum(t["Web"] for t in s.tokens.values()) < 10:
                        choices[Action("Place web", address(q))] = "match"
        if self.role == "manor" and s.phase == "wraith":
            for d in EDGES:
                q = at(s.figures["Wraith"], d)
                if q in practice.ALL_SPACES and s.figures.get("Pillar of Light")!=q:
                    choices[Action("Move Wraith", address(q))] = "match"
        return choices

    def act(self, owner, action):
        decision_owner = "spider" if self.combat.remaining else "paladin" if self.paladin_cards.damage else self.crusade.owner if self.crusade.active else self.role
        if owner != decision_owner or action not in (options := self.options()):
            raise ValueError("Unavailable action")
        s = self.board
        name = action.type
        if options[action] == "combat reaction":
            self.combat.act(action)
            self.revision+=1
            return
        if options[action] == "armor":
            if name=="Begin turn":self.covered=False
            else:self.paladin_cards.act(action)
            self.revision+=1
            return
        if options[action] == "paladin card":
            self.paladin_cards.act(action)
            self.revision += 1
            self.history.append("Paladin - "+name+" "+action.value)
            return
        if options[action] == "spider":
            self.revision += 1
            self.history.append(f"Spider - {name} {action.value}".rstrip())
            self.spider.act(action)
            return
        if name == "End turn" and self.role == "spider":
            s.hand = [self.crusade.rng.choice(["Eyes","Fangs","Webs"]) for _ in range(s.stats["Spirit"])]
        if options[action] == "skeleton":
            self.revision += 1
            self.history.append(f"Skeletons - {name} {action.value}".rstrip())
            self.skeletons.act(action)
            return
        if name == "End turn" and self.role == "skeletons":
            s.stats["Stability"] = min(12, s.stats["Stability"] + 2)
        if options[action] == "crusade":
            self.revision += 1
            if name != "Begin turn":
                self.history.append(f"{owner.title()} - {name} {action.value}".rstrip())
            if name == "Crusade":
                self.crusade.begin(point(action.value))
            else:
                self.crusade.act(action)
            return
        if options[action] != "match":
            if name == "End turn" and self.role == "paladin" and "hit spider" not in s.used:
                s.stats["Fury"] = min(5, s.stats["Fury"] + 1)
            role = self.role
            net = sorted(self.network()) if role == "warlock" and name == "End turn" else []
            super().act(owner, action)
            s = self.board
            if role == "manor" and name == "Perform ritual" and not self.winner:
                s.phase = "done"
            if role == "warlock" and name == "End turn":
                w = self.players["warlock"]
                if net:
                    for i in range(w.stats["Curses"]):
                        w.tokens.setdefault(net[i % len(net)], Counter())["Curse"] += 1
                    w.stats["Curses"] = 0
            return
        self.revision += 1
        self.history.append(f"{owner.title()} - {name} {action.value}".rstrip())
        if name == "Become Giant Spider":
            for unit in list(s.figures):
                if unit.startswith("Spiderling"):
                    del s.figures[unit]
            s.figures["Giant Spider"] = point(action.value)
            s.phase = "terror"
        elif name=="Sneak":
            s.figures["Warlock"]=point(action.value)
            s.stats["Magic cubes"]-=1
            s.phase="choose" if s.stats["Magic cubes"] else "done"
        elif name == "Place web":
            s.tokens.setdefault(point(action.value), Counter())["Web"] += 1
            s.hand.remove("Webs")
        elif name == "Move Wraith":
            s.figures["Wraith"] = point(action.value)
            s.stats["Moves left"] -= 1
            if not s.stats["Moves left"]:
                s.phase = "ritual"
        elif name.startswith("Dominate"):
            slot = int(name.split()[-1][:-1]) - 1
            self.filled_slots.add(slot)
            p = point(action.value)
            tokens = s.tokens[p]
            tokens.pop("Curse")
            if tokens["Treasure"]:
                tokens["Treasure"] -= 1
            else:
                del s.figures[next(n for n,q in s.figures.items() if n.startswith("Poltergeist") and q==p)]
            s.stats["Dominated pieces"] = len(self.filled_slots)
            if len(self.filled_slots) == 5:
                self.winner = self.role
            s.phase = "choose"
        elif name == "Pass ritual":
            s.phase = "done"
        elif name == "Continue to magic actions":
            s.phase = "choose"

    def observe(self):
        from .tile_faces import public_art

        data = super().observe()
        data["mode"] = "prototype"
        data["build"] = "auto-equip-2026-11-25"
        if self.combat.remaining:
            data["role"]="spider"
        elif self.paladin_cards.damage:
            data["role"]="paladin"
        if self.crusade.active:
            data["role"] = self.crusade.owner
        if not self.covered:
            if self.crusade.active:
                c = self.crusade
                if c.owner != "paladin":
                    data.update(hand=[], stats={}, history=[])
                elif c.favor_offer:
                    data["phase"] = "Choose a favor"
                elif self.board.phase in ("combat", "attack"):
                    data["combat"] = {"strength": self.board.stats["Strength"] + c.bonus,
                                      "defenses": {n:c.defense(n) for n in c.targets()[0]},
                                      "selected": c.selected if self.board.phase == "attack" else ""}
            if data["role"]=="paladin" and not self.paladin_cards.damage:
                cards=self.paladin_cards
                data["paladinCards"]={"played":sorted(cards.played),
                    "cards":{n:cards.catalog[n] for n in self.board.hand+sorted(cards.played) if n in cards.catalog},
                    "favorDeck":len(self.crusade.favors),"treasureDeck":len(self.crusade.treasures)}
            if self.crusade.active and self.crusade.owner in ("manor","paladin"):
                c=self.crusade
                names=c.treasure_offer+c.favor_offer
                data["offeredCards"]={n:self.paladin_cards.catalog[n] for n in names if n in self.paladin_cards.catalog}
            import json
            from pathlib import Path
            card_map=Path(__file__).resolve().parents[3]/"assets/private/card-art.json"
            if card_map.exists():
                data["cardArt"]=json.loads(card_map.read_text())
            sk = self.skeletons
            data["figures"].update(sk.outside)
            data["grounds"] = sk.grounds
            if self.role=="spider" and not self.crusade.active and not self.combat.remaining:
                data["spiderHand"]={c:self.board.hand.count(c) for c in set(self.board.hand)}
                if self.spider.pending_form:
                    data["spiderTransformation"] = self.spider.pending_form
            if self.role == "skeletons":
                data["march"] = {"active": sk.active, "command": sk.command,
                                 "order": sk.deployed() + ["Facedown"] * (5-len(sk.deployed())),
                                 "deployed": sk.deployed(),
                                 "deck": len(sk.deck), "equipped": sorted(sk.equipped),
                                 "abilities": {c["name"]:c for c in practice.profile("skeletons_actions.json") if c["group"]=="Ability" and c["name"] in sk.deployed()},
                                 "gearOwners": {n:c["group"].removesuffix(" gear") for n,c in sk.gear.items() if n in self.board.hand or n in sk.equipped},
                                 "cards": {n: sk.gear[n] for n in self.board.hand + sorted(sk.equipped)}}
            data["tileArt"] = {address(p): public_art(t) for p,t in self.board.tiles.items()}
            orientation = None
            if self.crusade.active and self.board.phase == "orient":
                orientation = (self.board.figures["Paladin"], "Orient room")
            elif self.role == "spider" and self.spider.target is not None:
                orientation = (self.spider.target, "Orient revealed tile")
            elif self.paladin_cards.pending and self.paladin_cards.pending[0] != "Prayer Beads":
                kind, target = self.paladin_cards.pending
                orientation = (target, "Rotate " + kind)
            if orientation:
                from .tile_faces import BY_ID, rotated
                target, action_type = orientation
                tile = self.board.tiles[target]
                base_walls = BY_ID[tile.tile_id].walls if tile.tile_id else "N"
                art = tile.tile_id + ".png" if tile.tile_id else "tile-entrance.png"
                data["orientation"] = {
                    "face": tile.face, "art": art, "space": address(target),
                    "action": action_type,
                    "walls": {a["value"]: rotated(base_walls, int(a["value"]))
                              for a in data["actions"] if a["type"] == action_type},
                }
            data["roomWalls"] = {address(p):t.walls for p,t in self.board.tiles.items() if t.walls}
        return data
