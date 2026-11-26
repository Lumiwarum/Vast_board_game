# Local visual assets

The rulebook credits Kyle Ferrin with illustrations, Nick Brachmann with graphic design and Leder Games with publication. The local cache contains third-party art from the base game. Original simulator code has a separate license. Public access to these resources does not establish permission to distribute their art. Keep private copies in the ignored `assets/private/` directory. Obtain the rights holder's permission before bundling original artwork in a distributed build. [Credits](https://vast.mm.livingrules.io/)

The browser can use schematic graphics without any downloaded art. To reproduce the private visual cache from the repository root, run the commands below. The first command downloads individually accessible illustrations from Living Rules. The second uses optional image tooling to extract the board and tile faces from a locally downloaded rulebook. [Official November 2019 PDF](https://cdn.shopify.com/s/files/1/0106/0162/7706/files/TMM_Rulebook__Nov_6_2019.pdf?v=1594699333)

## Public source snapshot

Use `python tools/export_public.py` to create `dist/vast-rl-public.zip`. Extract it to a new folder outside the original checkout and start a fresh Git repository in that folder. The archive omits private artwork, asset archives, and Git history. The old checkout has artwork in its history, so use the fresh repository for any public upload. Start Game.cmd runs the snapshot with schematic graphics and text controls.

```powershell
python tools/assets/fetch_art.py
python -m pip install pymupdf pillow
python tools/assets/extract_rulebook.py "path/to/TMM_Rulebook__Nov_6_2019.pdf"
```

See [the visual asset inventory](../docs/asset_inventory.md) for file names, image dimensions and audit results. The local table now uses the supplied Workshop player boards, map, cards and pieces when available. The extraction notes below describe the earlier print-and-play fallback. Running the earlier card extractor replaces the live card image index.

To import the Workshop tile faces and backs from the supplied archive, run this from the repository root on Windows.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools/assets/import_workshop_tiles.ps1 -Archive '../TTS_Assets_1226877155.zip'
```

The execution policy argument applies to that PowerShell process. The importer writes private PNGs used by the live table. Restart the local server after importing.

The local card UI uses original 2018 PnP PDFs from the supplied Drive folder. Favor PDF ID is 1SpvjlxkXnrJfI-t8MFCuAGwmoZIlRpt6 and treasure PDF ID is 1tDBnVrEEaIgdF0wr5QEXalxwOS4h8A9N. Save as assets/private/favor-cards.pdf and treasure-cards.pdf, then run python tools/assets/extract_card_art.py with PyMuPDF installed. It exports all nine favors and seven treasures plus card-art.json. These early printed card texts can differ from retail rules; the UI also displays the engine reference text.

Skeleton gear PDF ID: 187nIuiQpYXbZ8rhKSpIMxM2qqgI_nmj-. Skeleton identity PDF ID: 1A2ia1TEt_JAHxHAZVRf-5wYj6YD-Sjyg. Spider powers PDF ID: 197dQrt270DEMRLXHiyVcA717mVChCqUu. Save as gear-cards.pdf, skeleton-cards.pdf and power-cards.pdf under assets/private. The extractor matches exact title lines, filters each sheet to its card family, and exports 39 base-game images total. Artwork includes early PnP wording; engine reference text remains visible.
