# Five-player local play

Use one browser on localhost with Python adjudicating each choice on demand. The current offline export traverses complete decision trees for ten small exercises. A full match needs a live state that advances one decision at a time.

| Order | Implementation slice | Acceptance check |
| --- | --- | --- |
| 1 | Audit the retail setup, boards, cards, supply, tile walls, turn timing and errata. Reconcile the action catalogs with printed components. Add missing actions, variants and shared rules to the ledger. | Every printed component has a citation or a recorded edition question. Review the tile counts against retail setup. |
| 2 | Add seeded setup, shared state, turn order, phase progression, legal actions, atomic transitions and pending choices with an owner and continuation. Persist state, RNG and pending choices. | A seeded match cycles through all five seats twice. Restoring mid-choice produces the same legal choices and next draw. |
| 3 | Implement shared movement, walls, rotation, reveal, visibility, encounters, attacks, retreat and finite supplies. | Exercise blocked edges in both directions, role exceptions, nested choices and depletion on a shared board. |
| 4 | Implement the faction slices below, including their interactions with earlier slices. Introduce mechanics through the normal match API as each becomes available. | For each ledger row exercise timing, cost, eligible targets and effects. An illegal attempt cannot spend a resource. |
| 5 | Connect the player boards to the live match, including target highlighting, required choices, handoff cover, private hands, save/resume and winner display. | Pass the laptop through ordinary turns and out-of-turn decisions. Check the DOM, log and server response for leaks before revealing the next seat. |
| 6 | Run scripted cross-faction games and a human hot-seat session. Resolve remaining edition questions affecting play. | Reach each faction's victory through the live engine. Finish a fresh five-person game without state edits, including a save/resume. |

## Faction slices

- Paladin: hero cubes, all movement and encounter choices, combat, shrines, equipment, resource tracks and Spiderling victory.
- Skeletons: stability, March Order, individual skeleton powers, spawn/return, equipment, attacks and Paladin defeat.
- Spider: forms, powers, discards, webs, Spiderlings, Terror and escape. Check targeting and supply when changing form.
- Manor: walls, Wraiths, ritual patterns, interruptions and Seals. Test blocked patterns as well as the winning ritual.
- Warlock: spells, networks, curses, domination slots and Skittish. Test the same enemy entry before and after filling the 6+ slot, then resume the interrupted action.

## Using the ledger

Run python tools/full_game_coverage.py for a status breakdown by faction. Run it with --sync to append newly cataloged actions while preserving hand-entered rows. Add extra rows directly for printed rules missing from the catalogs and for shared systems. The key is role, group and action. Keep existing encounter evidence in traceability.csv.

Start each row at unaudited. Mark it specified after recording a retail source and page or component. Use implemented when reachable in a full match. Use verified after running the named pytest node against the full match. The checker validates ledger structure and test file references. Run pytest separately to execute the tests. Catalog counts alone cannot establish that every printed action has been inventoried.
