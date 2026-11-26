"""Export reviewed source paths without private assets or Git history."""

import re
import subprocess
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
ROOT_FILES = {
    ".gitignore", "AGENTS.md", "LICENSE", "Makefile", "README.md", "Start Game.cmd",
    "play.html", "play.py", "pyproject.toml", "uv.lock",
}
SOURCE_DIRS = {"docs", "examples", "src", "tests", "tools", "ui"}
SOURCE_SUFFIXES = {".csv", ".css", ".html", ".js", ".json", ".md", ".ps1", ".py", ".toml", ".ts"}
EMBEDDED_ASSET = re.compile(r"data:(?:image/|application/(?:pdf|zip|octet-stream))", re.I)


def allowed(path: PurePosixPath) -> bool:
    if len(path.parts) == 1:
        return path.name in ROOT_FILES
    if path.as_posix() == "assets/README.md":
        return True
    return (path.parts[0] in SOURCE_DIRS and path.suffix in SOURCE_SUFFIXES
            and all(not part.startswith(".") and part not in {"build", "dist", "node_modules"}
                    for part in path.parts))


def main():
    candidates = subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"], cwd=ROOT
    ).decode("utf-8").split("\0")
    public = {}
    for name in sorted(set(candidates)):
        if not name:
            continue
        path = PurePosixPath(name)
        if not allowed(path):
            continue
        source = ROOT.joinpath(*path.parts)
        if not source.exists():
            continue
        if source.is_symlink() or not source.resolve().is_relative_to(ROOT):
            raise SystemExit(f"Refusing linked file: {name}")
        contents = source.read_bytes()
        try:
            decoded = contents.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise SystemExit(f"Refusing non-UTF-8 file: {name}") from None
        if "\0" in decoded or EMBEDDED_ASSET.search(decoded):
            raise SystemExit(f"Refusing binary content or embedded asset: {name}")
        public[name] = contents

    output = ROOT / "dist" / "vast-rl-public.zip"
    output.parent.mkdir(exist_ok=True)
    if output.is_file():
        raise SystemExit(f"Output already exists: {output}. Move it aside before exporting again.")
    with ZipFile(output, "x", compression=ZIP_DEFLATED) as archive:
        for name, contents in public.items():
            archive.writestr(name, contents)
    print(f"Exported {len(public)} source files to {output}")


if __name__ == "__main__":
    main()
