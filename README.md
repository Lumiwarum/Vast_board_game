# Vast RL · The First Crusade

Choose **Faction actions** and a role to play an automatically adjudicated decision. Each role has an action position and a victory position. Select an action and its required target or card, then apply it. The engine resolves the result. Undo and replay are available within each position. **First Crusade** opens the original page 7 Paladin encounter.

The ten positions are independent, constructed examples using retail base-game rules. The faction reference includes additional printed actions for research. Unrestricted five-player play still requires the full turn scheduler, card exceptions, reactions and verified retail tile wall inventory. [Coverage and sources](docs/rules/automatic_actions.md)

## Open the demo

Double-click **play.html** to play offline in your browser. Keep it in this folder to see the local artwork. Each tab starts fresh faction positions. The HTML contains the playable branches generated from the Python engine. After changing the engine or rebuilding the client, regenerate the file with `python tools/build_html.py`.

For a shared localhost table, run `python play.py` with Python 3.12 or newer, then open http://127.0.0.1:8765. Pass `--port 8766` to choose a different port. The local server needs no third-party runtime packages. The First Crusade server table is shared across tabs and lasts until the process exits. Faction practice uses the same engine-generated decision graphs in both launch modes, with a separate history in each tab. Use Restart to reset the encounter.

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
- This scenario offers a restricted menu of actions at each decision. The other opening route, arbitrary room geometry, complete decks, full turns for all five roles, and expansion content await implementation. Each role?s victory condition also has a separate exercise. The encounter ends with a truncation.

## Research and implementation notes

[Rules inventory](docs/rules/overview.md) · [Rule-to-test traceability](docs/rules/traceability.csv) · [Open questions](docs/rules/open_questions.md) · [Errata](docs/rules/errata.md)

[Architecture](docs/architecture.md) · [Local API](docs/api.md) · [Base-game roadmap](docs/research_plan.md) · [RL roadmap](docs/rl_roadmap.md)

[Asset inventory](docs/asset_inventory.md) · [Private artwork setup and licensing](assets/README.md). Git excludes publisher art. Local private copies give the play table its original tiles, board and Paladin. The UI can run with CSS tiles and letter tokens when those images are absent.
