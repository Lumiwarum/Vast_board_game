# Current live prototype

The main user workflow is Start Game.cmd or python play.py --port 8784, followed by the localhost page. Start Game.cmd selects an available port and opens the browser. play.html opens the older offline practice positions and offers a link to the server. Existing running servers retain imported Python code, so restart the server after engine edits. A server restart creates a fresh match.

## Engine and UI ownership

- core/match.py contains Match, the authoritative live scheduler, observations and action dispatch. ScenarioMatch preserves the older endgame examples.
- core/crusade.py resolves Paladin reveal, attack ordering, shrine, treasure and cross-player interruptions.
- core/paladin_cards.py handles played cards, Sprint, rotations and Armor decisions.
- core/skeletons.py owns grounds, March Order, gear, activation and spawn.
- core/spider.py owns forms, movement windows and power-card resolution.
- server.py serves the live src/vast/ui/match.html at /. It exposes /api/match, /api/match/action, /api/match/reset and /api/match/undo.
- ui/src and tools/build_html.py build the older practice UI. The live match.html is served directly.

## Orientation contract

Every pending rotation publishes observation.orientation with face, art, space, action and walls. The walls object maps the legal angle strings to their resulting wall masks. The client displays the actual face and one preview per legal facing. Clicking submits the supplied action and angle.

Current producers are Crusade Orient room, Spider Orient revealed tile, Rotate Divination and Rotate Pathfinder. New faction reveal actions should use this same observation contract. Rotation permission still comes from the relevant rule or card.

The live table commits orientation in the triggering decision when there is one legal facing or all legal facings have the same wall mask. When all four angles are legal, it selects one with the match RNG, including when their wall masks differ. Remaining choices use the preview. An interrupt takes priority, and a covered handoff defers automatic orientation until the owning player uncovers it. This is a local play choice layered on the retail orientation rules.

The normal tileArt observation keeps Dark tiles concealed. Only the pending orientation exposes its revealed face. Commit the selected rotation through the engine before continuing the interrupted action. Covered handoffs omit the preview.

## Turns, interruptions and Undo

The UI sends the current decision owner and revision. The owner can differ from the turn seat during treasure offers, Spider placement, Skittish and Armor. Validate actions before mutation. Pending choices block unrelated movement and End turn.

The server snapshots a successful decision's preceding Match with deepcopy, including its random generator state, and Undo restores it with a new revision. Reset clears Undo history. Both match and history currently live in process memory.

Start Game.cmd enables **Debug: Next turn for this faction**. For a direct Python launch, add `--debug`. It ends the active turn and passes the intervening seats using normal turn transitions. A passed Spider keeps its current form. Required decisions block the control, and one Undo reverses the whole advance.

## Current limits

This is an evolving prototype. Warlock spell draws, learning and effects remain pending. Spider has laying, tending and hatching, with other spells and reactions still pending. All 15 base Skeleton gear cards have live effect paths. Paladin cards still need a complete rules audit, especially nested interruptions, optional replacement effects and Grit loss thresholds. Live Grit caps at 45 using the Workshop dial. Fury caps at five, and Light and lamps share eight physical tokens.

Shared component supply is derived from the board, faction counters, and pieces held in Warlock domination slots. The Warlock board shows the occupied slots.

The Wraith and Warlock each choose a figure-free tile on their own first turn. The Manor assigns up to three Omens to its five power tracks and the treasure and ritual draw track. `core/manor.py` runs funded powers in printed order. Shift and Swap carry the pieces, clear edge markers, and queue tile facings through the shared orientation contract. If a Shift carries an enemy onto the Warlock's space, Skittish runs before the pending orientation resumes. Dark tiles remain concealed when moved. The Manor starts with three private rituals from the 13-card deck. Rituals validate the card's path at any quarter-turn and grant the Portent printed on the card. The end-of-turn track places at least one treasure when supply and a legal empty Dark tile permit, then draws funded cards and requires discards down to five. Only discards refill the deck. The local rule retires completed rituals even though the printed example discards them.

Live Favor, Treasure, and Spider Power draws use the same refill rule. The engine reshuffles that deck's discard pile only when a draw reaches an empty deck. The Spider draws from 12 physical cards. Boxed cards remain outside the discard piles.

## Verification

Run .venv/Scripts/python.exe -m pytest -q from the repository. Tests include live HTTP progression, Undo, rotation observations, Paladin card interactions, Spider casting windows and grounds-to-Armory routes. tests/test_orientation.py exercises actual live Match decisions for Eyes and Divination and checks that concealed tile art stays concealed outside the preview.

Retail sources and edition questions belong in docs/rules. Maintain full_game.csv as audited evidence grows. Existing passing tests do not certify complete retail rules coverage.

Treasure/favor decisions publish offeredCards with card instructions only after the appropriate handoff is uncovered. The UI shows the Manor's two offers and the Paladin's selected offer alongside current cards. Never populate offeredCards on a covered observation.

Cards render in #cards below the map with explicit offer and keep decisions. During handoff this area is cleared. Current server build marker is auto-equip-2026-11-25. If new UI talks to an older Python process, restart with Start Game.cmd.

core/combat.py supplies the Skeleton-to-Spider hit placement continuation. Paladin Crusade still owns its own Spider placement sequence. Both remove the old form and decrement surviving Spiderlings. Skeleton melee respawns the attacker after either hit or miss; Shooty ranged attacks preserve the attacker. Spider Fangs hitting Paladin grants Blood and leaves Paladin Health unchanged under Formidable. Combat still needs broader card-specific on-hit and Hexomancer auditing.

The card shelf now occupies the bottom of the live table. Standard cards use a 200px panel; Skeleton identity and gear use 150px panels. Card selections use the selection dialog, with explicit action names and card previews. Back closes the dialog without changing state, allowing Prepare or other legal interrupts.

User-selected prototype behavior automatically puts kept Paladin favors and treasures into play. Active abilities still require player input. This differs from the retail optional hand-to-play step and is intentional for this prototype. Skeleton gear drawn by Arm enters the equipped collection immediately. There is no Equip gear action. Regression assertions in test_crusade cover automatic Paladin placement.

Skeleton cards are grouped in five March Order columns. Only deployed identities appear in the order observation; remaining columns say Facedown. Gear owner metadata comes from its printed group and does not disclose the hidden March Order. Equipped gear for a revealed Skeleton appears under its identity. Equipped gear for reserve Skeletons stays in the separate inventory until deployment. tests/test_skeleton_march.py checks automatic equip-to-reserve without leaking its identity into the order or map.

Receiving a Skeleton gear card and keeping a Paladin card automatically puts it into play under the user-selected prototype rules. Passive effects apply as implemented. Activated effects require their legal timing, targets and costs. Spider power cards remain consumable cards in hand. A reserve Skeleton?s equipped gear reveals its owner name on the gear but never reveals its hidden March Order slot or creates a map figure.
