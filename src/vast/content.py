import json
from importlib.resources import files

from .core.state import Config


def manifest(config: Config) -> dict:
    if config.pack != "base":
        raise ValueError("Unsupported content pack")
    data = json.loads(files("vast").joinpath("packs/base/manifest.json").read_text())
    if config.scenario != data["scenario"]:
        raise ValueError("Unsupported scenario")
    return data
