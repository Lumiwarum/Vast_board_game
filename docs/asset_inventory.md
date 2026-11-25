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
| [Steam Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=1226877155) | Description credits a Leder Games commission. No mod file was available at the default Windows Workshop cache or Steam item path. Atlas layout, component edition and individual image URLs remain unverified. |

To inspect an existing TTS copy later, place a saved-game or Workshop JSON file and its lawfully obtained image cache in `assets/private/tts/`. A local save is ordinarily under `Documents/My Games/Tabletop Simulator/Saves`. Read the file as data. For a custom deck, inspect its FaceURL, BackURL, NumWidth, NumHeight and CardIDs before extracting any card. The same card number can refer to different images across deck definitions. Record the exact mapping and rights before importing an atlas.

Run `python tools/assets/inspect_tts.py assets/private/tts/save.json` to print the declared deck layouts, object and card identifiers, and image URLs. The tool reads JSON locally without executing scripts or retrieving the URLs.

A subsequent audit identified the official Workshop room deck and 45 card indices. The room atlas returned a regional notice, leaving the retail face-by-face wall inventory unverified. The user subsequently selected the separate Drive tile sheet as the artwork source. [Official Workshop listing](https://steamcommunity.com/sharedfiles/filedetails/?id=1226877155)

The [user-selected tile sheet](https://drive.google.com/file/d/19KFib3UlznH9JZdhr1CsrbgK5-4bKKMQ/view) supplies 51 front images and three distinct backs. Source-page and row-major slot numbers form each asset ID, e.g. `sheet-5-14`. The [manifest](../src/vast/packs/base/tile_faces.json) records the upright walls for every copy. Private 675 ? 675 crops live in `assets/private/`. The board uses the rulebook Entrance in addition to these faces.
