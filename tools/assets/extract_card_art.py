"""Crop original PnP card PDFs from assets/private into named local images."""
import json
from pathlib import Path
import fitz

root=Path(__file__).resolve().parents[2]
catalog=json.loads((root/"src/vast/packs/base/paladin_actions.json").read_text(encoding="utf8"))
names={c["name"] for c in catalog if c["group"] in ("Favor cards","Treasures")}
skeletons=json.loads((root/"src/vast/packs/base/skeletons_actions.json").read_text())
names.update(c["name"] for c in skeletons if c["group"].endswith(" gear"))
names.update(("Shooty","Casty","Stabby","Slashy","Screamy","Eyes","Fangs","Webs"))
mapping={}
for filename in ("favor-cards.pdf","treasure-cards.pdf","gear-cards.pdf","skeleton-cards.pdf","power-cards.pdf"):
    path=root/"assets/private"/filename
    if not path.exists():
        continue
    for page in fitz.open(path):
        for drawing in page.get_drawings():
            rect=drawing["rect"]
            if not ((160<rect.width<200 and 230<rect.height<280) or (120<rect.width<135 and 170<rect.height<190)):
                continue
            text=page.get_textbox(rect)
            allowed=names
            if filename=="gear-cards.pdf":
                allowed={c["name"] for c in skeletons if c["group"].endswith(" gear")}
            elif filename=="skeleton-cards.pdf":
                allowed={"Shooty","Casty","Stabby","Slashy","Screamy"}
            elif filename=="power-cards.pdf":
                allowed={"Eyes","Fangs","Webs"}
            name=next((n for n in sorted(allowed,key=len,reverse=True) if n in {line.strip() for line in text.splitlines()}),None)
            if not name or name in mapping:
                continue
            file="card-"+name.lower().replace(" ","-")+".png"
            page.get_pixmap(matrix=fitz.Matrix(2,2),clip=rect).save(root/"assets/private"/file)
            mapping[name]=file
(root/"assets/private/card-art.json").write_text(json.dumps(mapping,indent=2))
print(mapping)
