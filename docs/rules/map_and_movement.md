# Map and movement

Coordinates below count from zero at the north-west crypt. The x-axis runs east and y runs south. This coordinate convention belongs to the simulator.

| Starting spaces from the printed diagram | Coordinates |
| --- | --- |
| Starting Pit, Lit | (3,3) |
| Entrance, Lit, wall to north | (3,6) |
| Armories, marked backs | (1,1), (5,1), (1,5), (5,5) |
| Dark neighbors of Pit | (3,2), (2,3), (4,3), (3,4) |
| Dark neighbors of Entrance | (2,6), (4,6) |

The interior grid is 7 × 7. Outside it, grounds connect to multiple crypts and hedges divide the perimeter. The full setup reserves 45 regular tiles before dealing six Dark tiles. [Rulebook, p. 3](https://cdn.shopify.com/s/files/1/0106/0162/7706/files/TMM_Rulebook__Nov_6_2019.pdf?v=1594699333#page=3)

Check both facing edges for a wall. The Paladin's ordinary move needs an orthogonally adjacent tile with an open crossing. He cannot enter a bare crypt or the grounds. On entering a Dark tile during Crusade, show its Lit face and let the player orient it with an opening back to the origin. Fill newly connected empty crypts from the tile stack. Then resolve the face. [Rulebook, p. 4](https://cdn.shopify.com/s/files/1/0106/0162/7706/files/TMM_Rulebook__Nov_6_2019.pdf?v=1594699333#page=4) [Rulebook, p. 6](https://cdn.shopify.com/s/files/1/0106/0162/7706/files/TMM_Rulebook__Nov_6_2019.pdf?v=1594699333#page=6)

In the printed encounter, (2,6) opens east toward the Entrance and west toward (1,6). A Dark tile fills (1,6). The other edge pair is walled. [Rulebook, p. 7](https://cdn.shopify.com/s/files/1/0106/0162/7706/files/TMM_Rulebook__Nov_6_2019.pdf?v=1594699333#page=7)

Later movement work includes the grounds graph, breaches, force walls, webs, ethereal traversal and moving whole tiles with their pieces. Page 4 also requires filling newly opened edges after shifts, rotation and breaches.

## Live prototype movement audit

Sprint uses sequential Lit-only destinations and excludes compulsory enemies, walls, force walls and the pillar. Crusade can enter Dark tiles and requires orientation and combat decisions. Both consume hero cubes. Web entry ends Sprint.

Skeletons use grounds openings, crypts, five-step activations and token stops. Sorcerer uses two open-edge steps; Giant Spider uses three steps and one wall crossing per turn; Spiderlings use four steps per figure and may cross walls, with casting restricted to completed routes. Wraith crosses walls and crypts. Warlock crosses walls and crypts but Sneak must finish on Dark, Pit or crypt spaces, within two steps or three after the matching domination upgrade.

The prototype still needs complete forced-attack handling for Skeleton movement into Spider forms and poltergeists, and general movement interruptions outside Crusade. Audit these before certifying all faction movement.

Source: https://vast.mm.livingrules.io/
