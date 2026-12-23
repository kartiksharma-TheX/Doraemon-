#!/usr/bin/env python3
"""Fetches the CC0 textures and models named in Tools/assets.csv, checks each against its md5, and packs them for Unity.

  get-assets.py                 fetch what the list names (the build runs this)
  get-assets.py --list OUT ID.. describe Poly Haven assets: list rows, average colours and preview pictures

The files are not kept in Git. If this has not been run, the game uses plain colours and simple shapes instead."""
import csv, hashlib, json, os, pathlib, sys, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
LIST = ROOT / "Tools/assets.csv"
FIELDS = ["id", "kind", "map", "url", "md5", "bytes"]
OUT = {"texture": ROOT / "Assets/_Project/Art/Downloaded", "model": ROOT / "Assets/_Project/Resources/Props"}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Nightpost-game-build"}), timeout=120) as r:
        return r.read()


def describe(out, ids):
    from PIL import Image
    import io
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    w = csv.writer(sys.stdout, lineterminator="\n")
    for name in ids:
        kind, name = name.split(":")
        files = json.loads(get("https://api.polyhaven.com/files/" + name)); size = "2k" if kind == "texture" else "1k"
        info = json.loads(get("https://api.polyhaven.com/info/" + name))
        print("#", name, "|", ", ".join(info["authors"]), "|", info.get("dimensions"), "|", info.get("polycount"), "|", " ".join(files))
        rows = [(m, files[m][size]["jpg"]) for m in files if isinstance(files[m], dict) and size in files[m] and "jpg" in files[m][size] and m not in ("Displacement", "AO", "Rough", "nor_dx", "Metal")]
        if kind == "model":
            f = files["fbx"][size]["fbx"]; rows.append(("fbx", f)); print("#   uses", " ".join(f.get("include", {})))
            Image.open(io.BytesIO(get(f"https://cdn.polyhaven.com/asset_img/thumbs/{name}.png?width=512"))).convert("RGBA").save(out / f"{name}.png")
        for m, f in rows:
            w.writerow([name, kind, m, f["url"], f["md5"], f["size"]])
            if kind == "texture" and m == "Diffuse":
                im = Image.open(io.BytesIO(get(f["url"]))).convert("RGB"); print("#   average", im.resize((1, 1), Image.BOX).getpixel((0, 0)))
                im.resize((512, 512), Image.LANCZOS).save(out / f"{name}.png")


def fetch():
    from PIL import Image, ImageChops
    import io
    by = {}; folder = OUT["texture"]
    for r in csv.DictReader(open(LIST, newline="")): by.setdefault((r["kind"], r["id"]), []).append(r)
    for (kind, name), rows in by.items():
        for f in OUT.values(): f.mkdir(parents=True, exist_ok=True)
        clear = None
        for r in rows:
            data = get(r["url"]); got = hashlib.md5(data).hexdigest()
            if got != r["md5"]: sys.exit(f"::error title=Asset changed::{r['url']} has md5 {got}, the list says {r['md5']}. Nothing was used.")
            m = r["map"]
            if m == "arm":  # shade, roughness, metal -> what both Lit shaders read: metal, shade, detail, smoothness
                shade, rough, metal = Image.open(io.BytesIO(data)).convert("RGB").split()
                Image.merge("RGBA", (metal, shade, Image.new("L", shade.size, 255), ImageChops.invert(rough))).save(folder / f"{name}_mask.png", compress_level=1)
            elif m == "opacity": clear = Image.open(io.BytesIO(data)).convert("L")
            elif m == "fbx": (OUT["model"] / f"{name}.fbx").write_bytes(data)
            else: (folder / f"{name}_{ {'Diffuse': 'colour', 'nor_gl': 'normal'}[m] }.jpg").write_bytes(data)
        if clear:  # see-through parts go into the colour picture
            colour = folder / f"{name}_colour.jpg"; im = Image.open(colour).convert("RGB"); im.putalpha(clear); im.save(folder / f"{name}_colour.png"); colour.unlink()
        print(name, "ok")


if __name__ == "__main__":
    describe(sys.argv[2], sys.argv[3:]) if sys.argv[1:2] == ["--list"] else fetch()
