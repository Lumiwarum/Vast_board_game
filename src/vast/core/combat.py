"""Shared defending Spider hit and placement continuation."""
from .state import Action,EDGES,at
from . import practice

class Combat:
    def __init__(self,game):
        self.game=game
        self.remaining=0
        self.anchor=None

    def hit_spider(self,unit):
        g=self.game
        s=g.board
        stats=g.players["spider"].stats
        stats["Spiderlings left"]=max(0,stats["Spiderlings left"]-1)
        origin=s.figures.pop(unit)
        if not stats["Spiderlings left"]:
            g.winner="paladin"
        elif not unit.startswith("Spiderling"):
            g.spider.form = "Spiderlings"
            self.remaining=stats["Spiderlings left"]
            self.anchor=origin
            g.covered=True

    def options(self):
        if self.game.covered:return [Action("Begin turn")]
        return [Action("Place Spiderling",practice.address(at(self.anchor,d)))
                for d in EDGES if at(self.anchor,d) in self.game.board.tiles
                and self.game.board.figures.get("Pillar of Light")!=at(self.anchor,d)]

    def act(self,a):
        if a.type=="Begin turn":
            self.game.covered=False
            return
        self.anchor=practice.point(a.value)
        s=self.game.board
        ident=1
        while f"Spiderling {ident}" in s.figures:ident+=1
        s.figures[f"Spiderling {ident}"]=self.anchor
        self.remaining-=1
        if not self.remaining:self.game.covered=True
