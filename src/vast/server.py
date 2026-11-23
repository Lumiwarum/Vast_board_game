import argparse
import json
import mimetypes
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from .core.engine import Action, VastGame

UI = Path(__file__).with_name("ui")
ART = Path(__file__).resolve().parents[2] / "assets" / "private"
ART_FILES = {
    "paladin.png",
    "tile-dark.png",
    "tile-poltergeist.png",
    "tile-entrance.png",
    "enemy-poltergeist.png",
    "armory.png",
    "pit.png",
    "header.jpg",
    "board.png",
    "tile-armory-dark.png",
    "tile-starting-pit.png",
    "skeletons.png",
    "spider.png",
    "manor.png",
    "warlock.png",
}


class Table(HTTPServer):
    def __init__(self, port: int):
        super().__init__(("127.0.0.1", port), Handler)
        self.game = VastGame()
        self.revision = 0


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

    def do_GET(self) -> None:
        if self.path == "/api/table":
            self.state()
            return
        static = {"/": UI / "index.html", "/app.js": UI / "app.js", "/style.css": UI / "style.css"}
        static.update({"/assets/private/" + name: ART / name for name in ART_FILES})
        path = static.get(self.path)
        if path is None or not path.is_file():
            self.send_error(404)
            return
        self.reply(
            200, path.read_bytes(), mimetypes.guess_type(path)[0] or "application/octet-stream"
        )

    def do_POST(self) -> None:
        if self.path not in ("/api/action", "/api/reset"):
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
    args = parser.parse_args()
    with Table(args.port) as table:
        print(f"Vast playtest at http://127.0.0.1:{table.server_port}", flush=True)
        table.serve_forever()
