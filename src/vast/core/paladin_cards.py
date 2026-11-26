"""Paladin's persistent cards, shared with the live Crusade resolver."""
from collections import Counter
from . import practice
from .state import Action, EDGES, at
from .visibility import visible_spaces

class PaladinCards:
    def __init__(self,game):
        self.game=game
        self.played={"Vigor","Illuminate"}
        self.catalog={c["name"]:c for c in practice.profile("paladin_actions.json")
                      if c["group"] in ("Favor cards","Treasures")}
        self.box=[]
        self.pending=None
        self.sprint=0
        self.damage=0

    def options(self):
        s=self.game.board
        if self.damage:
            return [Action("Use Armor"),Action("Take damage")]
        if self.pending:
            kind,p=self.pending
            if kind=="Prayer Beads":
                return [Action("Prayer reward",v) for v in ("Fury","Light")]
            angles=(0,90,180,270)
            if kind=="Divination":
                from .tile_faces import BY_ID,rotated
                valid=[a for a in angles if any(at(p,d) in s.tiles and d not in rotated(BY_ID[s.tiles[p].tile_id].walls,a)
                       and {"N":"S","S":"N","E":"W","W":"E"}[d] not in s.tiles[at(p,d)].walls for d in EDGES)]
                angles=valid or angles
            return [Action("Rotate "+kind,str(a)) for a in angles]
        acts=[Action("Play card",c) for c in s.hand if c in self.catalog]
        if s.stats["Light"] and "Illuminate" in self.played:
            p=s.figures["Paladin"]
            for q in visible_spaces(s, p, max_range=1):
                if q not in s.tiles:continue
                tokens=s.tokens.get(q,Counter())
                if tokens["Web"]:acts.append(Action("Illuminate remove web",practice.address(q)))
                if not tokens["Lamp"] and s.stats["Light"]+sum(t["Lamp"] for t in s.tokens.values())<=8:
                    acts.append(Action("Illuminate place lamp",practice.address(q)))
        p=s.figures["Paladin"]
        if self.sprint:
            acts.append(Action("Finish Sprint"))
            acts.extend(Action("Sprint step",practice.address(at(p,d))) for d in EDGES
                        if self.open(p,d) and s.tiles[at(p,d)].lit and not self.forced(at(p,d)))
            if s.stats["Hero cubes"] > 0 and s.stats["Strength"]<4:acts.append(Action("Prepare"))
        elif not self.game.crusade.active and s.stats["Hero cubes"] > 0 and any(
                self.open(p,d) and s.tiles[at(p,d)].lit and not self.forced(at(p,d)) for d in EDGES):
            acts.append(Action("Start Sprint"))
        breaches = self.walls(p) if self.game.available("Breach") else []
        if "Vigor" in self.played and s.stats["Fury"]:
            acts.extend(Action("Vigor breach",d) for d in breaches)
        if "Magic Mace" in self.played and "Magic Mace" not in s.used:
            acts.extend(Action("Magic Mace breach",d) for d in breaches)
        if "Conjure" in self.played and "Conjure" not in s.used and self.game.available("Force Wall"):
            acts.extend(Action("Conjure",d) for d in EDGES if self.open(p,d))
        if "Divination" in self.played and s.stats["Light"]:
            acts.extend(Action("Divination",practice.address(q)) for q,t in s.tiles.items() if not t.lit)
        if "Pillar of Light" in self.played and s.stats["Light"]>=2:
            acts.extend(Action("Pillar of Light",practice.address(at(p,d))) for d in EDGES
                        if self.open(p,d) and at(p,d) not in s.figures.values() and s.tiles[at(p,d)].face!="Entrance")
        if self.game.crusade.active and s.phase=="shrine" and "Prayer Beads" in self.played:
            acts.append(Action("Use Prayer Beads"))
        if self.game.crusade.active and s.phase=="attack" and self.game.crusade.selected in ("Sorcerer","Giant Spider") and "Fire Brand" in self.played and s.stats["Fury"]>=3:
            acts.append(Action("Use Fire Brand"))
        return acts

    def forced(self,p):
        return any(q==p and (n in self.game.skeletons.order or n in ("Giant Spider","Sorcerer") or n.startswith("Poltergeist")) for n,q in self.game.board.figures.items())

    def open(self,p,d):
        s=self.game.board
        q=at(p,d)
        return q in s.tiles and practice.can_enter(s.tiles,p,d) and practice.boundary(p,q) not in s.forces and s.figures.get("Pillar of Light")!=q

    def walls(self,p):
        s=self.game.board
        return [d for d in EDGES if at(p,d) in practice.ALL_SPACES and
                (d in s.tiles[p].walls or at(p,d) in s.tiles and
                 {"N":"S","S":"N","E":"W","W":"E"}[d] in s.tiles[at(p,d)].walls or practice.boundary(p,at(p,d)) in s.forces)]

    def expand(self,p):
        from .tile_faces import BY_ID
        from .state import Tile
        s=self.game.board
        for d in EDGES:
            q=at(p,d)
            if d not in s.tiles[p].walls and q in practice.ALL_SPACES and q not in s.tiles and self.game.stack:
                ident=self.game.stack.pop()
                s.tiles[q]=Tile(BY_ID[ident].face,False,tile_id=ident)

    def box_card(self,name):
        self.played.remove(name)
        self.box.append(name)

    def act(self,a):
        from .tile_faces import BY_ID,rotated
        s=self.game.board
        p=s.figures["Paladin"]
        name,v=a.type,a.value
        if name=="Play card":
            s.hand.remove(v)
            self.played.add(v)
        elif name in ("Use Armor","Take damage"):
            if name=="Use Armor":self.box_card("Armor")
            victim=self.game.players["paladin"].stats
            victim["Health"]=max(0,victim["Health"]-self.damage+int(name=="Use Armor"))
            self.damage=0
            if not victim["Health"]:self.game.winner="skeletons"
            self.game.covered=True
        elif name=="Prepare":
            s.stats["Hero cubes"]-=1
            s.stats["Strength"]+=1
            s.stats["Defense"]+=1
        elif name=="Start Sprint":
            s.stats["Hero cubes"]-=1
            self.sprint=4 if "Winged Boots" in self.played else 2
        elif name=="Finish Sprint":self.sprint=0
        elif name=="Sprint step":
            q=practice.point(v)
            s.figures["Paladin"]=q
            self.sprint-=1
            tokens=s.tokens.get(q,Counter())
            if tokens["Web"]:self.sprint=0
            for k in ("Web","Blood","Cackling skulls"):
                if tokens[k]:tokens[k]-=1
            self.game.trigger_skittish(p, q)
        elif name.endswith("breach"):
            if name.startswith("Vigor"):s.stats["Fury"]-=1
            else:s.used.add("Magic Mace")
            q=at(p,v)
            edge=practice.boundary(p,q)
            if edge in s.forces:s.forces.remove(edge)
            else:
                s.tokens.setdefault(p, Counter())["Breach " + v] += 1
                s.tiles[p].walls=s.tiles[p].walls.replace(v,"")
                if q in s.tiles:
                    s.tiles[q].walls=s.tiles[q].walls.replace({"N":"S","S":"N","E":"W","W":"E"}[v],"")
            self.expand(p)
        elif name=="Conjure":
            s.forces.add(practice.boundary(p,at(p,v)))
            s.used.add("Conjure")
        elif name=="Divination":
            s.stats["Light"]-=1
            self.pending=("Divination",practice.point(v))
        elif name.startswith("Rotate "):
            kind,q=self.pending
            tile=s.tiles[q]
            tile.rotation=tile.art_rotation=int(v)
            tile.walls=rotated(BY_ID[tile.tile_id].walls,int(v)) if tile.tile_id else rotated("N",int(v))
            self.game.remove_wall_markers(q)
            if kind=="Divination":
                tile.lit=True
                self.game.place_room_piece(q, tile.face)
            self.expand(q)
            self.pending=None
        elif name=="Pillar of Light":
            s.stats["Light"]-=2
            s.figures["Pillar of Light"]=practice.point(v)
        elif name=="Use Fire Brand":
            s.stats["Fury"]-=3
            self.game.crusade.fire_brand=True
        elif name=="Use Prayer Beads":
            self.box_card("Prayer Beads")
            self.game.crusade.draw_favors()
            self.pending=("Prayer Beads",p)
        elif name=="Prayer reward":
            self.game.gain("paladin", v, 2)
            self.pending=None
        else:
            s.stats["Light"]-=1
            q=practice.point(v)
            token=s.tokens.setdefault(q,Counter())
            if name=="Illuminate remove web":token["Web"]-=1
            else:
                token["Lamp"]+=1
                if "Pathfinder" in self.played:self.pending=("Pathfinder",q)

    def start(self):
        if "Halo" in self.played:self.game.gain("paladin", "Light")
        if "Holy Symbol" in self.played:self.game.gain("paladin", "Fury")
