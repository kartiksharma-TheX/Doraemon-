#!/usr/bin/env python3
"""Writes a .meta file for everything under Assets that has none, with an id made from its path, so ids never change."""
import hashlib, os, pathlib
os.chdir(pathlib.Path(__file__).resolve().parent.parent)
for p in sorted(pathlib.Path("Assets").rglob("*")):
    m = pathlib.Path(str(p) + ".meta")
    if p.name.startswith(".") or p.suffix == ".meta" or m.exists(): continue
    m.write_text(f"fileFormatVersion: 2\nguid: {hashlib.md5(('nightpost:' + p.as_posix()).encode()).hexdigest()}\n" + ("folderAsset: yes\n" if p.is_dir() else ""))
    print(m)
