# Visual asset inventory

All imported game illustrations are private local references. Kyle Ferrin illustrated the game and Nick Brachmann created its graphic design. The audit verified the images below by decoding them and inspecting their contents. The cache is optional for gameplay. Redistribution permission for these images has not been established. [Game credits](https://vast.mm.livingrules.io/)

## Board and encounter

The following files are under `assets/private/`. Each is extracted from an embedded image in the publisher's November 2019 rulebook. Page 3 shows the starting layout and page 7 shows the playable example. The rotation of each face matches those printed diagrams. [Source PDF](https://cdn.shopify.com/s/files/1/0106/0162/7706/files/TMM_Rulebook__Nov_6_2019.pdf?v=1594699333)

| Local identifier | Category and description | Page | Local format and pixels | Treatment and intended use |
|---|---|---:|---|---|
| board.png | Map, 7×7 crypts and surrounding grounds | 3 | PNG 803×803 | Complete board, rotated to setup orientation |
| tile-armory-dark.png | Face-down Armory with crossed swords | 3 | PNG 92×92 | Complete face for map |
| tile-starting-pit.png | Lit starting Pit | 3 | PNG 91×91 | Complete face for map |
| tile-dark.png | Dark tile back | 7 | PNG 440×437 | Complete face for map |
| tile-entrance.png | Lit Entrance with north wall | 7 | PNG 440×440 | Complete face for map |
| tile-poltergeist.png | Lit rug and bookshelves with east/west exits | 7 | PNG 440×440 | Complete face in example orientation |
| enemy-poltergeist.png | Poltergeist figure | 7 | PNG 159×230 | Isolated figure, alpha mask restored |
| cover.jpg | Exterior of manor | 1 | JPEG 665×860 | Complete background illustration, resized for UI |

## Living Rules images

Each linked original is individually available. These are complete web images. The UI may use portraits and the cover as illustrations. Tile symbols and diagrams are reference material. All local paths below are relative to `assets/private/`.

| Local identifier | Source image and description | Format and pixels |
|---|---|---|
| header.jpg | [Manor exterior and game logotype](https://vast.mm.livingrules.io/assets/image/header.jpg) | JPEG 884×644 |
| paladin.png | [Paladin figure](https://vast.mm.livingrules.io/assets/image/Paladin_Figure.png) | PNG 626×856 |
| skeletons.png | [Skeleton figure](https://vast.mm.livingrules.io/assets/image/skeletons_scale.png) | PNG 498×647 |
| spider.png | [Spider role illustration](https://vast.mm.livingrules.io/assets/image/spider_group_shot.png) | PNG 819×1116 |
| manor.png | [Wraith illustration](https://vast.mm.livingrules.io/assets/image/wraith_2.png) | PNG 367×305 |
| warlock.png | [Warlock illustration](https://vast.mm.livingrules.io/assets/image/enchanter_concept001.png) | PNG 553×708 |
| blood.png | [Blood symbol](https://vast.mm.livingrules.io/assets/image/5_icon_blood.png) | PNG 61×61 |
| treasure.png | [Treasure symbol](https://vast.mm.livingrules.io/assets/image/5_icon_chest.png) | PNG 61×61 |
| poltergeist.png | [Poltergeist symbol](https://vast.mm.livingrules.io/assets/image/5_icon_geist.png) | PNG 61×61 |
| pit.png | [Pit symbol](https://vast.mm.livingrules.io/assets/image/5_icon_pit.png) | PNG 61×61 |
| armory.png | [Armory symbol](https://vast.mm.livingrules.io/assets/image/5_icon_armory.png) | PNG 61×61 |
| shrine.png | [Shrine symbol](https://vast.mm.livingrules.io/assets/image/5_icon_shrine.png) | PNG 61×61 |
| map-reference.png | [Map reference diagram](https://vast.mm.livingrules.io/assets/image/4_map.png) | PNG 284×368 |
| tile-reference.png | [Reveal reference diagram](https://vast.mm.livingrules.io/assets/image/4_tiles.png) | PNG 285×217 |

## Other candidates

| Source | Audit result |
|---|---|
| [Publisher resources](https://ledergames.com/pages/resources/) | Confirms official links to the media kit, setup sheets, and Living Rules adaptation. |
| [Base game](https://ledergames.com/products/vast-the-mysterious-manor) | Publisher provides a component list and links the rulebook, sheets, card library and TTS mod. |
| [Setup sheets](https://cdn.shopify.com/s/files/1/0106/0162/7706/files/VastTMM_Setup_Sheets.pdf?v=1636393315) | Linked by the publisher. No separate player-board image imported. |
| [Media kit](https://drive.google.com/drive/folders/1119OxrfqAArBEKACCt8OFCItuq4KGVkd?usp=sharing) | Listed by the publisher. Folder contents and individual usage terms unverified. |
| [Card library](https://cards.ledergames.com/) | Site responds with a JavaScript application. Individual card faces and reuse rights unverified. |
| [Steam Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=1226877155) | Description credits a Leder Games commission. The supplied archive contains the Workshop JSON, a URL-to-file manifest, and cached assets. The Warlock player board was verified and imported into the private cache. |

The live table uses the Warlock board from `TTS_Assets_1226877155.zip`, entry `Images/0102_httpsiimgurcommZfrvjKjpg.jpg` under the archive's top-level folder. The Workshop JSON assigns [its image URL](https://i.imgur.com/mZfrvjK.jpg) to the custom tile named **The Warlock**. The 2400×2550 JPEG shows the retail 3+ Sneak upgrade and 6+ curse-loss benefit. The earlier Enchanter image is backed up locally as `assets/private/tts/enchanter-pnp.jpg`.

The same archive supplies the other six player boards, the cropped 7×7 map from the Workshop table image, and 20 standee and marker images. The Workshop boards and piece art feed the live table. Setup sheets and reviewed atlases are available under `assets/private/tts/review/`, and the source JSON and archive manifest are under `assets/private/tts/`. Previous player boards and card images are backed up in `assets/private/tts/pre-workshop/`.

| Workshop atlas | Grid | Matched faces and use |
|---|---|---|
| Favors | 5×4 | 9 Paladin favors |
| Treasures | 5×4 | 7 Paladin treasures |
| Skeletons | 5×2 | 5 base Skeleton identities |
| Skeleton Gear | 7×4 | 15 base gear cards, cells 12–26 (zero-based) |
| Spider Powers | 5×4 | 3 unique powers, with four copies of each in the Workshop deck |
| Rituals | 5×4 | 13 face images. Cell 7 supplies the artwork for the existing straight three-Seal ritual. |
| Spells | 5×4 | 10 Warlock spell face images for reference |
| Manor Tiles / Armory Tiles | 7×7 / 3×3 | All 45 regular rooms, four Armories, Entrance, and starting Pit are mapped to the live tile IDs by face and upright wall mask. The live table uses the two Workshop backs and those 51 faces. Artwork similarity breaks ties between copies with the same face and walls. |

The archive manifest records failed downloads for the base and expansion rulebook PDFs. The board, card and piece imports use the supplied image entries.

The Workshop's object data provides tile indices and board images. Its Lua buttons adjust Grit, Stability, and Terror dials. It supplies no card or player-board action buttons. The live browser places its own controls over printed action boxes and uses the current observation's legal choices for both those controls and the card buttons.

The Workshop figures, including the Eggs, Wraith, and Warlock, are transparent PNG images attached to token objects. The live board shows these as 2D standees inside the occupied cells. Multiple figures can share a cell. Force Walls use the Workshop edge-marker art, and Curses use the Workshop counter. Omen, Portent, Seal, Magic, and Spells cubes are built-in colored TTS blocks. The archive's OBJ belongs to a separate table object.

The Manor and Warlock card shelves can show their respective card art as references. The Manor's current ritual stays in its in-hand panel, and only the match engine supplies playable actions. All imported artwork remains under the private asset cache.

To inspect an existing TTS copy later, place a saved-game or Workshop JSON file and its lawfully obtained image cache in `assets/private/tts/`. A local save is ordinarily under `Documents/My Games/Tabletop Simulator/Saves`. Read the file as data. For a custom deck, inspect its FaceURL, BackURL, NumWidth, NumHeight and CardIDs before extracting any card. The same card number can refer to different images across deck definitions. Record the exact mapping and rights before importing an atlas.

Run `python tools/assets/inspect_tts.py assets/private/tts/save.json` to print the declared deck layouts, object and card identifiers, and image URLs. The tool reads JSON locally without executing scripts or retrieving the URLs.

A subsequent audit identified the official Workshop room deck and 45 card indices. The room atlas returned a regional notice, leaving the retail face-by-face wall inventory unverified. The user subsequently selected the separate Drive tile sheet as the artwork source. [Official Workshop listing](https://steamcommunity.com/sharedfiles/filedetails/?id=1226877155)

The [user-selected tile sheet](https://drive.google.com/file/d/19KFib3UlznH9JZdhr1CsrbgK5-4bKKMQ/view) supplies 51 front images and three distinct backs. Source-page and row-major slot numbers form each asset ID, e.g. `sheet-5-14`. The [manifest](../src/vast/packs/base/tile_faces.json) records the upright walls for every copy. Private 675 ? 675 crops live in `assets/private/`. The board uses the rulebook Entrance in addition to these faces.
