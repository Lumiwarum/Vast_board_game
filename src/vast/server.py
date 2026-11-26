from copy import deepcopy
import argparse
import json
import mimetypes
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from .core.engine import Action, VastGame
from .core.match import Match
from .core.tile_faces import CATALOG

UI = Path(__file__).with_name("ui")
ART = Path(__file__).resolve().parents[2] / "assets" / "private"

ART_FILES = (
    {f.id + ".png" for f in CATALOG}
    | {f.back + ".png" for f in CATALOG}
    | {
        "paladin.png",
        "tile-dark.png",
        "tile-poltergeist.png",
        "tile-entrance.png",
        "enemy-poltergeist.png",
        "armory.png",
        "pit.png",
        "header.jpg",
        "board.png",
        "board-workshop.jpg",
        "tile-armory-dark.png",
        "tile-starting-pit.png",
        "skeletons.png",
        "spider.png",
        "manor.png",
        "warlock.png",
    }
)


ART_FILES.update(p.name for p in ART.glob("card-*.png"))
ART_FILES.update(p.name for p in ART.glob("piece-*.png"))
ART_FILES.update(p.name for p in ART.glob("workshop-tile-*.png"))
ART_FILES.update(f"player-board-{role}.jpg" for role in ("paladin","skeletons","spider","manor","warlock","sorcerer","spiderlings"))


class Table(HTTPServer):
    def __init__(self, port: int, *, debug: bool = False):
        super().__init__(("127.0.0.1", port), Handler)
        self.match = Match()
        self.match_history = []
        self.game = VastGame()
        self.revision = 0
        self.debug = debug


class Handler(BaseHTTPRequestHandler):
    server: Table

    def reply(self, status: int, data: bytes, mime: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def state(self) -> None:
        obs = self.server.game.observe("paladin")
        obs["revision"] = self.server.revision
        self.reply(200, json.dumps(obs).encode(), "application/json")

    def match_state(self):
        state = self.server.match.observe()
        state["canUndo"] = bool(self.server.match_history)
        if self.server.debug:
            state["debugNextTurn"] = self.server.match.can_debug_next_turn()
        return state

    def do_GET(self) -> None:
        if self.path == "/api/match":
            self.reply(200, json.dumps(self.match_state()).encode(), "application/json")
            return
        if self.path == "/api/table":
            self.state()
            return
        static = {"/": UI / "match.html", "/practice": UI / "index.html", "/app.js": UI / "app.js", "/style.css": UI / "style.css"}
        static.update({"/assets/private/" + name: ART / name for name in ART_FILES})
        path = static.get(self.path)
        if path is None or not path.is_file():
            self.send_error(404)
            return
        self.reply(
            200, path.read_bytes(), mimetypes.guess_type(path)[0] or "application/octet-stream"
        )

    def do_POST(self) -> None:
        if self.path not in ("/api/action", "/api/reset", "/api/match/action", "/api/match/reset",
                             "/api/match/undo", "/api/match/debug-next-turn"):
            self.send_error(404)
            return
        if self.path == "/api/match/debug-next-turn" and not self.server.debug:
            self.send_error(404)
            return
        if self.headers.get_content_type() != "application/json":
            self.send_error(415)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 1024:
                raise ValueError
            data = json.loads(self.rfile.read(length))
            if self.path.startswith("/api/match/"):
                match = self.server.match
                if data["revision"] != match.revision:
                    self.send_error(409, "Match changed")
                    return
                if self.path.endswith("/reset"):
                    fresh = Match()
                    fresh.revision = match.revision + 1
                    self.server.match = fresh
                    self.server.match_history.clear()
                elif self.path.endswith("/undo"):
                    if not self.server.match_history:
                        raise ValueError("Nothing to undo")
                    restored = self.server.match_history.pop()
                    restored.revision = match.revision + 1
                    self.server.match = restored
                elif self.path.endswith("/debug-next-turn"):
                    advanced = deepcopy(match)
                    advanced.debug_next_turn(data["role"])
                    self.server.match_history.append(match)
                    self.server.match = advanced
                else:
                    previous = deepcopy(match)
                    match.act(data["role"], Action(**data["action"]))
                    self.server.match_history.append(previous)
                self.reply(200, json.dumps(self.match_state()).encode(), "application/json")
                return
            if data["revision"] != self.server.revision:
                self.send_error(409, "Table changed. Refresh.")
                return
            if self.path == "/api/reset":
                self.server.game.reset()
            else:
                self.server.game.step(Action(**data["action"]))
        except (ValueError, TypeError, KeyError):
            self.send_error(400, "Invalid request")
            return
        self.server.revision += 1
        self.state()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--open-browser", action="store_true")
    parser.add_argument("--debug", action="store_true", help="Enable the same-faction next-turn control.")
    args = parser.parse_args()
    with Table(args.port, debug=args.debug) as table:
        print(f"Vast playtest at http://127.0.0.1:{table.server_port}", flush=True)
        if args.open_browser:
            import webbrowser
            webbrowser.open(f"http://127.0.0.1:{table.server_port}/")
        table.serve_forever()
