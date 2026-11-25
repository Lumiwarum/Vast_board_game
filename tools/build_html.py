"""Export the small worked encounter as an offline browser page."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vast.core.engine import VastGame
from vast.core.practice import TITLES
from vast.core.practice_export import graph


def export() -> None:
    nodes: list[dict] = []

    def visit(game: VastGame) -> int:
        index = len(nodes)
        observation = game.observe("paladin")
        children: list[int] = []
        nodes.append({"observation": observation, "next": children})
        for action in game.legal_actions("paladin"):
            branch = VastGame.restore(game.snapshot())
            branch.step(action)
            children.append(visit(branch))
        return index

    visit(VastGame())
    ui = ROOT / "src/vast/ui"
    css = (ui / "style.css").read_text(encoding="utf-8")
    js = (ui / "app.js").read_text(encoding="utf-8")
    page = (ROOT / "ui/index.html").read_text(encoding="utf-8")
    practices = {}
    for role in TITLES:
        data = graph(role)
        data["victory"] = graph(role, victory=True)
        catalog = ROOT / f"src/vast/packs/base/{role}_actions.json"
        data["reference"] = json.loads(catalog.read_text(encoding="utf-8-sig"))
        practices[role] = data
    encoded = json.dumps(practices, separators=(",", ":")).replace("<", r"\u003c")
    page = page.replace('id="faction-data">{}</script>', f'id="faction-data">{encoded}</script>')
    (ui / "index.html").write_text(page, encoding="utf-8")
    branches = json.dumps(nodes, separators=(",", ":")).replace("<", r"\u003c")
    page = page.replace('<link rel="stylesheet" href="/style.css">', f"<style>{css}</style>")
    page = page.replace("/assets/private/", "./assets/private/")
    page = page.replace(
        '<script type="module" src="/app.js"></script>',
        f'<script type="application/json" id="offline-encounter">{branches}</script>'
        f'<script type="module">{js}</script>',
    )
    launcher = """<dialog id="local-launch"><h2>Play the shared game</h2>
<p>Open Start Game.cmd in this folder to start a fresh five-player game in your browser.</p>
<p><a href="http://127.0.0.1:8778/">Open the running prototype</a></p>
<button onclick="this.closest('dialog').close()">Open offline practice positions</button></dialog>
<script>document.getElementById('local-launch').showModal()</script>"""
    (ROOT / "play.html").write_text(page.replace("</body>", launcher + "</body>"), encoding="utf-8")


if __name__ == "__main__":
    export()
