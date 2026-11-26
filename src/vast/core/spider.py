"""Form-dependent power card decisions for the live Spider."""
from collections import Counter
from . import practice
from .decks import draw_cards
from .state import Action, EDGES, Tile, at
from .tile_faces import BY_ID, rotated
from .visibility import visible_spaces

FORMS = ("Giant Spider", "Sorcerer", "Spiderlings")

class Spider:
    def __init__(self,game):
        self.game=game
        self.form="Giant Spider"
        self.pending_form = ""
        self.pending=""
        self.remaining=0
        self.seen=set()
        self.target=None
        self.deck = ["Eyes", "Fangs", "Webs"] * 4
        self.discard = []
        rng = game.crusade.rng
        rng.shuffle(self.deck)
        game.players["spider"].hand = draw_cards(self.deck, self.discard, rng, 3)

    @property
    def s(self):
        return self.game.board

    def figures(self):
        return {n:p for n,p in self.s.figures.items() if n in ("Giant Spider","Sorcerer") or n.startswith("Spiderling")}

    def start(self):
        self.pending_form = ""
        self.pending=""
        self.active_mover = ""
        self.finished_movers = set()
        self.moves={}
        self.crossed=False
        self.s.phase="terror" if self.game.round==1 else "form"

    def discard_power(self, card):
        self.s.hand.remove(card)
        self.discard.append(card)

    def redraw(self):
        self.discard.extend(self.s.hand)
        self.s.hand = draw_cards(self.deck, self.discard, self.game.crusade.rng, self.s.stats["Spirit"])

    def spaces(self):
        figures=self.figures()
        if self.form=="Spiderlings":return set(figures.values())-self.seen
        p=next(iter(figures.values()))
        if self.form=="Sorcerer":return visible_spaces(self.s, p)
        return {at(p,d) for d in EDGES if at(p,d) in self.s.tiles}

    def options(self):
        s=self.s
        if self.target is not None:
            tile=s.tiles[self.target]
            angles = {a:rotated(BY_ID[tile.tile_id].walls,a) for a in (0,90,180,270)}
            connecting = [a for a,walls in angles.items() if any(
                at(self.target,d) in s.tiles and d not in walls and
                {"N":"S","S":"N","E":"W","W":"E"}[d] not in s.tiles[at(self.target,d)].walls
                for d in EDGES)]
            return [Action("Orient revealed tile",str(a)) for a in (connecting or list(angles))]
        if self.pending:
            result=[Action("Finish spell")]
            for p in self.spaces():
                if self.pending=="Eyes" and not s.tiles[p].lit:
                    result.append(Action("Reveal with Eyes",practice.address(p)))
                if self.pending=="Webs" and s.tokens.get(p,Counter())["Web"]<3 and self.game.available("Web"):
                    result.append(Action("Weave Web",practice.address(p)))
                if self.pending=="Fangs":
                    result.extend(Action("Bite",n) for n,q in s.figures.items() if q==p and
                                  (n=="Paladin" or n.startswith("Poltergeist") or n in self.game.skeletons.order))
            return result
        if s.phase=="form":
            return [Action("Choose form", form) for form in FORMS]
        if s.phase == "merge spiderlings":
            return [Action("Choose Spiderling", unit) for unit in sorted(self.figures())]
        if s.phase=="terror":
            return practice.legal(s)+[Action("End turn")]
        result=[Action("End turn")]
        convert={"Giant Spider":"Fangs","Sorcerer":"Eyes","Spiderlings":"Webs"}[self.form]
        for card in sorted(set(s.hand)) if not self.active_mover else []:
            for power in set((card,convert)):
                result.append(Action("Cast "+power,card))
        if self.active_mover:
            result.append(Action("Finish Spiderling movement"))
        for n,p in self.figures().items():
            if self.form == "Spiderlings" and (n in self.finished_movers or
                    self.active_mover and n != self.active_mover):
                continue
            if self.moves.get(n,0):
                for d in EDGES:
                    q=at(p,d)
                    if q not in s.tiles:continue
                    clear=practice.can_enter(s.tiles,p,d) and practice.boundary(p,q) not in s.forces
                    if clear or self.form=="Spiderlings" or self.form=="Giant Spider" and not self.crossed:
                        result.append(Action("Move "+n,practice.address(q)))
            if s.tokens.get(p,Counter())["Blood"] and not s.tokens[p]["Egg"]:
                result.append(Action("Collect Blood",practice.address(p)))
        p=next(iter(self.figures().values()))
        if self.form=="Giant Spider" and p==(3,6) and s.stats["Terror"]>=12 and self.moves.get("Giant Spider",0):
            result.append(Action("Escape"))
        return result

    def finish_effect(self):
        self.remaining-=1
        if self.remaining<=0:self.pending=""

    def spend_movement(self, unit):
        self.moves[unit] -= 1
        if self.form == "Spiderlings":
            self.active_mover = unit
            if not self.moves[unit]:
                self.finished_movers.add(unit)
                self.active_mover = ""

    def transform(self, form, space):
        for unit in self.figures():
            del self.s.figures[unit]
        if form == "Spiderlings":
            count = self.game.players["spider"].stats["Spiderlings left"]
            for number in range(1, count + 1):
                self.s.figures[f"Spiderling {number}"] = space
        else:
            self.s.figures[form] = space
        self.form = form
        self.pending_form = ""
        self.s.phase = "terror"

    def act(self,a):
        s=self.s
        name,v=a.type,a.value
        if name=="Choose form":
            if v == self.form:
                s.phase = "terror"
            elif self.form == "Spiderlings":
                self.pending_form = v
                s.phase = "merge spiderlings"
            else:
                self.transform(v, s.figures[self.form])
        elif name == "Choose Spiderling":
            self.transform(self.pending_form, s.figures[v])
        elif name in ("Feed","Scare"):
            if name=="Feed":s.stats["Blood"]-=3
            else:self.discard_power(v)
            s.stats["Terror"]=min(12,s.stats["Terror"]+1)
            s.used.add(name)
            practice.update_dial(s)
        elif name=="Finish Terror phase":
            s.phase="movement"
            self.moves={n:{"Sorcerer":2,"Giant Spider":3,"Spiderlings":4}[self.form] for n in self.figures()}
        elif name=="Finish Spiderling movement":
            self.finished_movers.add(self.active_mover)
            self.active_mover = ""
        elif name.startswith("Cast "):
            self.discard_power(v)
            self.pending=name[5:]
            self.seen=set()
            self.remaining= len(set(self.figures().values())) if self.form=="Spiderlings" else 2 if self.form=="Giant Spider" else 1
        elif name=="Finish spell":self.pending=""
        elif name=="Reveal with Eyes":self.target=practice.point(v)
        elif name=="Orient revealed tile":
            p=self.target
            tile=s.tiles[p]
            tile.walls=rotated(BY_ID[tile.tile_id].walls,int(v))
            tile.rotation=tile.art_rotation=int(v)
            tile.lit=True
            for d in EDGES:
                q=at(p,d)
                if d not in tile.walls and q in practice.ALL_SPACES and q not in s.tiles and self.game.stack:
                    ident=self.game.stack.pop()
                    s.tiles[q]=Tile(BY_ID[ident].face,False,tile_id=ident)
            self.game.place_room_piece(p, tile.face)
            if tile.face == "Blood":
                self.game.gain("spider", "Blood")
            self.seen.add(p)
            self.target=None
            self.finish_effect()
        elif name=="Weave Web":
            p=practice.point(v)
            s.tokens.setdefault(p,Counter())["Web"]+=1
            self.seen.add(p)
            self.finish_effect()
        elif name=="Bite":
            p=s.figures[v]
            if v in self.game.skeletons.order:self.game.skeletons.spawn(v,True)
            elif v!="Paladin":
                del s.figures[v]
                self.game.return_unattached_curses(p)
            self.game.gain("spider", "Blood")
            self.seen.add(p)
            self.finish_effect()
        elif name.startswith("Move "):
            unit=name[5:]
            p=s.figures[unit]
            q=practice.point(v)
            direction=next(d for d in EDGES if at(p,d)==q)
            if not practice.can_enter(s.tiles,p,direction) or practice.boundary(p,q) in s.forces:
                self.crossed=True
            s.figures[unit]=q
            tokens=s.tokens.get(q,Counter())
            for kind in ("Lamp","Cackling skulls"):
                if tokens[kind]:tokens[kind]-=1
            self.spend_movement(unit)
            self.game.trigger_skittish(p, q)
        elif name=="Collect Blood":
            s.tokens[practice.point(v)]["Blood"]-=1
            self.game.gain("spider", "Blood")
        elif name=="Escape":self.game.winner="spider"
