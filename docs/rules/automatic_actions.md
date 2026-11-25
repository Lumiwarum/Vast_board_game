# Automatic retail rules coverage

The browser opens ten independent practice positions. Each decision is generated in Python. The HTML export enumerates the legal continuations for each position and stores the resulting states. Human players choose the action, target and discard when applicable. The reference catalog describes additional printed abilities and cards.

| Faction | Automatic action position | Automatic victory position |
| --- | --- | --- |
| Paladin | Last hero cube, Prepare, Sprint over open edges, Crusade, shrine choice and forced poltergeist combat | Optional attack against the last Spiderling, strict Strength comparison |
| Skeletons | Casty at an Armory after movement, skull placement with supply and cost, Arm, Loot or Breach | Shooty?s ranged Strike, visibility, additional cost and a fatal hit on the Paladin |
| Spider | Feed and Scare, selected power discard, once-per-turn restrictions and retail Terror dial updates | Giant Spider at the Entrance at 12 Terror, with one step available to escape |
| Manor | One wall allowance followed by up to three Wraith steps, including through force walls | A clear straight seven-room ritual, placement of the poltergeist, Wraith movement and fourteen Seals |
| Warlock | Final magic cube, Sneak, Syphon, Summon Poltergeist or Conjure Treasure, including network growth | Choose a qualifying treasure or poltergeist to fill the last domination slot |

The positions end at their stated decision boundary. Only a fulfilled victory condition declares a winner. Their compact maps and card hands are test fixtures. The user-selected TMM Tiles sheet supplies individual faces and wall masks. The regular stack contains 45 distinct copies. The sheet has five Armories, and retail setup uses four. Independent retail equivalence remains unverified. The automated suite checks every reachable node and edge of these positions, with independent rule assertions for costs, thresholds, targets, outcomes and invalid actions.

## Remaining base-game work

A full game needs continuous rounds, the complete retail tile stack, full private decks and supply accounting, every card exception, interruptions with explicit decision ownership, and tests covering interactions between roles. For example, a Warlock must react when an enemy enters its space, and a Spider hit in a large form can interrupt the active player for a sequence of Spiderling placements. The current finite exports cannot certify completeness for those games.

## References

The final rulebook gives setup on page 3, common map and combat rules on pages 4?5, and the five role chapters on pages 6?15. The component photographs and printed board sources for specific track values are recorded in the profiles under `src/vast/packs/base`. [Retail rulebook](https://cdn.shopify.com/s/files/1/0106/0162/7706/files/TMM_Rulebook__Nov_6_2019.pdf?v=1594699333) ? [Character setup sheets](https://cdn.shopify.com/s/files/1/0106/0162/7706/files/VastTMM_Setup_Sheets.pdf?v=1636393315) ? [Publisher card library](https://github.com/LederCards/cards/tree/master/content/card-images/vast/en-US)
