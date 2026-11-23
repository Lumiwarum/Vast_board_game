# Local visual assets

The rulebook credits Kyle Ferrin with illustrations, Nick Brachmann with graphic design and Leder Games with publication. The local cache contains third-party art from the base game. Original simulator code has a separate license. Public access to these resources does not establish permission to distribute their art. Keep private copies in the ignored `assets/private/` directory. Obtain the rights holder's permission before bundling original artwork in a distributed build. [Credits](https://vast.mm.livingrules.io/)

The browser can use schematic graphics without any downloaded art. To reproduce the private visual cache from the repository root, run the commands below. The first command downloads individually accessible illustrations from Living Rules. The second uses optional image tooling to extract the board and tile faces from a locally downloaded rulebook. [Official November 2019 PDF](https://cdn.shopify.com/s/files/1/0106/0162/7706/files/TMM_Rulebook__Nov_6_2019.pdf?v=1594699333)

```powershell
python tools/assets/fetch_art.py
python -m pip install pymupdf pillow
python tools/assets/extract_rulebook.py "path/to/TMM_Rulebook__Nov_6_2019.pdf"
```

See [the visual asset inventory](../docs/asset_inventory.md) for file names, image dimensions and audit results.
