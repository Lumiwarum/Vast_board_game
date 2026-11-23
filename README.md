# Vast RL · The First Crusade

Play the Paladin encounter illustrated on page 7 of *Vast: The Mysterious Manor*. Move west from the Entrance, turn the revealed corridor, and decide how many hero cubes to commit before attacking. The map, action buttons and headless interface all use the same Python engine.

## Open the demo

From this directory, run `python play.py` with Python 3.12 or newer, then open http://127.0.0.1:8765. Pass `--port 8766` to choose a different port. The local server needs no third-party runtime packages. Its single table is shared across tabs and lasts until the process exits. Use Restart to reset the encounter.

To reproduce the illustrated hit, choose **Crusade west**, either legal orientation, **Prepare** twice, then **Resolve attack**. You should finish with 5 Grit, 1 Light and 1 Fury. Try attacking at Strength 1 to see the retreat. A miss with unused cubes stops at the encounter boundary, before end-of-turn Fury.

## Development

```sh
uv sync --locked
uv run pytest
uv run ruff check .
uv run mypy src
uv run python examples/basic_simulation.py
uv run python examples/inspect_game_state.py
```

The TypeScript source lives in `ui/src`. The compiled browser module ships with the package. To rebuild after a client change, run `npm ci` and `npm run build` inside `ui`. The client uses the browser DOM directly.

## What this build covers

- The starting interior layout, Paladin resources and fixed encounter draw from the printed example. The other regular face types shuffle deterministically within the physical supply.
- Paladin edge checks, two legal room rotations, expansion at the open crypt, the forced encounter, Prepare interruptions, strict hit comparison, retreat and resource updates.
- Player and spectator observations, atomic action validation, structured events and replay-based restore. Inspect trusted state with the separate CLI.
- This scenario offers a restricted menu of actions at each decision. The other starting route, arbitrary room geometry, favor cards, later turns, victory checks, four other roles and expansion content await implementation. The encounter ends with a truncation.

## Research and implementation notes

[Rules inventory](docs/rules/overview.md) · [Rule-to-test traceability](docs/rules/traceability.csv) · [Open questions](docs/rules/open_questions.md) · [Errata](docs/rules/errata.md)

[Architecture](docs/architecture.md) · [Local API](docs/api.md) · [Base-game roadmap](docs/research_plan.md) · [RL roadmap](docs/rl_roadmap.md)

[Asset inventory](docs/asset_inventory.md) · [Private artwork setup and licensing](assets/README.md). Git excludes publisher art. Local private copies give the play table its original tiles, board and Paladin. The UI can run with CSS tiles and letter tokens when those images are absent.
