# Working on the local game

The current milestone is a complete five-player retail base game on one laptop. Start with [the implementation plan](docs/local-play-plan.md) and [full-game action ledger](docs/rules/full_game.csv). Run commands from this directory.

- For rule decisions, cite the retail rulebook page, setup sheet, board space, card or applicable erratum. Record unresolved edition differences in docs/rules/open_questions.md. The early Enchanter board and the retail Warlock board differ.
- src/vast/core/engine.py and server.py are entry points for the existing encounter and API. practice.py, endgames.py and practice_export.py implement bounded examples. Inspect those implementations and their tests before reusing a transition.
- Keep authoritative state, action validation, random draws, costs and effects in Python. Give the browser an observation for the current viewer and that viewer's legal choices. Validate the acting player and target again when committing. An invalid action must leave state and RNG unchanged.
- The live localhost game uses src/vast/core/match.py and src/vast/ui/match.html. Edit match.html directly for live UI changes. core/engine.py and ui/src are the older finite encounter and practice interface.
- Edit browser sources in ui/src, ui/index.html and src/vast/ui/style.css. Rebuild with npm run build in ui, then python tools/build_html.py from here. Preserve the existing offline examples when adding the localhost match.
- For each rules change, update its ledger row with a retail citation and test the legal case, the nearest illegal case and any interrupt or victory timing affected. Record full-game verification only after exercising the normal match entry point.
- Run python tools/full_game_coverage.py and python -m pytest -q using the project environment. Launch the table with python play.py. Keep local publisher artwork under assets/private as described in assets/README.md.

- Read docs/development-context.md for the current live engine modules, pending decisions, Undo and orientation contract. Orientation previews must use their action field when submitting. Derive facings from server legal actions and preserve concealed faces outside an active reveal decision.

- User-selected card behavior: Arm automatically equips Skeleton gear, and kept Paladin cards automatically enter play. Preserve manual activation and costs. Keep reserve Skeleton identities hidden in March Order even when their gear is owned. Spider power cards remain consumable hand cards.
