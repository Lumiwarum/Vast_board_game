"""Trusted local inspection only."""

from dataclasses import asdict
from pprint import pprint

from vast.core.engine import VastGame

game = VastGame()
pprint(asdict(game.state))
print("Hidden tile stack:", game.stack)
