#!/usr/bin/env python3
"""Free (CC0) model packs for human_model.py and creature_model.py: download once, then read.

  python model_packs.py                                  which packs are here, and their folders
  python model_packs.py humans                           download and check one before it is needed
  python model_packs.py humans --archive ara3d-data.tgz  use a copy carried from another computer

A pack is one npm tarball, pinned by version and SHA-512, unpacked into a cache that every game
shares (FORJIA_CACHE, else the user's cache folder). npm is used because most networks that block
model sites still allow it, and a published version never changes. This module also reads .glb
files, including meshopt-compressed ones (EXT_meshopt_compression), which Godot, Unity and Unreal
do not all open. --dry-run downloads and writes nothing; --json prints one object. Exit codes: 0
done, 2 bad input, no network or a file that does not match. Standard library only.
"""

from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import io
import json
import math
import os
import shutil
import struct
import sys
import tarfile
import tempfile
import traceback
import urllib.request
from array import array
from pathlib import Path

from make_model import InputError

REGISTRY = "https://registry.npmjs.org"
PACKS = {
    "humans": {
        "package": "ara3d-data", "version": "1.4.0", "check": "assets/base.pack", "megabytes": 97,
        "sha512": "qgfC8Y6zxFBqHnEQpLPBw77ork592V7IMYHe+UEmNWWqC7qPsPvtYW8VvFeM"
                  "NxkH7yOGXRmckuMUQL0u1udtGQ==",
        "licence": "CC0-1.0",
        "author": "MakeHuman (Data Collection AB, Joel Palmius, Jonas Hauquier) and community "
                  "asset authors",
        "source": "http://www.makehumancommunity.org"},
    "creatures": {
        "package": "@netforge/asset-library-files", "version": "0.2.0",
        "check": "library/index.json", "megabytes": 34,
        "sha512": "X4gGGUruDss512QMgHkYtJye5UUQptptEgk5bS0yCpJ7E8XBeh5cH9LHKkb0"
                  "Ia3hWBBZZU/IIL4/qByJlijTDQ==",
        "licence": "CC0-1.0", "author": "Quaternius (Kenney for the mini_ and blocky_ models)",
        "source": "https://quaternius.com"},
}
COMPONENTS = {5120: ("b", 127), 5121: ("B", 255), 5122: ("h", 32767), 5123: ("H", 65535),
              5125: ("I", 1), 5126: ("f", 1)}
WIDTHS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


# ---------------------------------------------------------------- download and cache

def cache_root() -> Path:
    if os.environ.get("FORJIA_CACHE"):
        return Path(os.environ["FORJIA_CACHE"]) / "packs"
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local"
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Caches"
    else:
        base = os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache"
    return Path(base) / "forjia" / "packs"


def tarball_url(pack: dict) -> str:
    name = pack["package"]
    return f"{REGISTRY}/{name}/-/{name.rsplit('/', 1)[-1]}-{pack['version']}.tgz"


def pack_folder(name: str) -> Path:
    pack = PACKS[name]
    return cache_root() / f"{pack['package'].replace('/', '_').lstrip('@')}-{pack['version']}"


def ensure(name: str, archive: str | None = None) -> Path:
    """The unpacked folder of a pack; downloads it the first time. archive: a .tgz already here."""
    pack, folder = PACKS[name], pack_folder(name)
    if (folder / pack["check"]).is_file():
        return folder
    url = tarball_url(pack)
    if archive:
        try:
            data = Path(archive).read_bytes()
        except OSError as exc:
            raise InputError(f"cannot read {archive}: {exc}") from exc
    else:
        print(f"downloading the {name} pack once ({pack['megabytes']} MB, {pack['licence']}): "
              f"{url}", file=sys.stderr)
        try:
            with urllib.request.urlopen(url, timeout=120) as reply:
                data = reply.read()
        except OSError as exc:
            raise InputError(f"cannot download the {name} pack from {url}: {exc}. Without a "
                             "network, give model_packs.py a copy with --archive, or use "
                             "make_model.py or model_kit.py") from exc
    found = base64.b64encode(hashlib.sha512(data).digest()).decode()
    if found != pack["sha512"]:
        raise InputError(f"the {name} pack does not match its SHA-512; nothing was unpacked")
    folder.parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="unpack-", dir=folder.parent))
    try:
        unpack(data, work)
        if not (work / pack["check"]).is_file():
            raise InputError(f"the {name} pack has no {pack['check']}")
        if folder.exists():
            shutil.rmtree(folder)
        work.rename(folder)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return folder


def unpack(data: bytes, folder: Path) -> None:
    """Plain files only, without the leading package/, never outside the folder."""
    root = folder.resolve()
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        for member in tar:
            parts = Path(member.name).parts[1:]
            if not member.isfile() or not parts:
                continue
            target = root.joinpath(*parts)
            if ".." in parts or root not in target.resolve().parents:
                raise InputError(f"unsafe path in the pack: {member.name}")
            target.parent.mkdir(parents=True, exist_ok=True)
            source = tar.extractfile(member)
            if source:
                target.write_bytes(source.read())


def notice(name: str) -> dict:
    """What to record in docs/assets.csv for a model made from a pack."""
    pack = PACKS[name]
    return {"licence": pack["licence"], "author": pack["author"], "source": pack["source"],
            "package": f"{pack['package']}@{pack['version']}"}


# ---------------------------------------------------------------- the humans pack

def read_pack(path: Path) -> tuple[dict, dict]:
    """(meta, {array name: array}) of one .pack file: gzip, "MHP1", a JSON header, raw arrays."""
    data = gzip.decompress(path.read_bytes())
    if data[:4] != b"MHP1":
        raise InputError(f"{path.name} is not an asset pack")
    size = struct.unpack_from("<I", data, 4)[0]
    head = json.loads(data[8:8 + size])
    codes = {"Float32Array": "f", "Uint32Array": "I", "Uint16Array": "H", "Int16Array": "h",
             "Uint8Array": "B"}
    out = {}
    for entry in head["arrays"]:
        values = array(codes[entry["type"]])
        start = 8 + size + entry["offset"]
        values.frombytes(data[start:start + entry["length"] * values.itemsize])
        if sys.byteorder == "big":
            values.byteswap()
        out[entry["name"]] = values
    return head["meta"], out


# ---------------------------------------------------------------- meshopt decompression

def decode_vertices(data: bytes, count: int, stride: int) -> bytearray:
    """EXT_meshopt_compression, mode ATTRIBUTES (format version 0)."""
    if data[0] != 0xA0:
        raise InputError("unsupported meshopt vertex format")
    out, at = bytearray(count * stride), 1
    last = bytearray(data[len(data) - stride:])
    most = min(256, (8192 // stride) & ~15)
    for first in range(0, count, most):
        rows = min(most, count - first)
        groups = (rows + 15) // 16
        for k in range(stride):
            head, at = at, at + (groups + 3) // 4
            values = bytearray()
            for g in range(groups):
                mode = data[head + g // 4] >> (g % 4 * 2) & 3
                if mode == 0:
                    values += bytes(16)
                elif mode == 3:
                    values += data[at:at + 16]
                    at += 16
                else:
                    bits = 2 * mode
                    full, extra = (1 << bits) - 1, at + 2 * bits
                    for i in range(16):
                        v = data[at + i * bits // 8] >> (8 - bits - i * bits % 8) & full
                        if v == full:
                            v, extra = data[extra], extra + 1
                        values.append(v)
                    at = extra
            value, place = last[k], first * stride + k
            for i in range(rows):
                v = values[i]
                value = value + (-(v & 1) ^ v >> 1) & 255
                out[place] = value
                place += stride
            last[k] = value
    return out


def decode_triangles(data: bytes, count: int) -> list[int]:
    """EXT_meshopt_compression, mode TRIANGLES."""
    if data[0] & 0xF0 != 0xE0:
        raise InputError("unsupported meshopt index format")
    most = 13 if data[0] & 15 >= 1 else 15
    edges, corners = [(0, 0)] * 16, [0] * 16
    e = v = following = last = 0
    at, table, out = 1 + count // 3, data[len(data) - 16:], []

    def far():
        nonlocal at, last
        value = shift = 0
        while True:
            byte = data[at]
            at += 1
            value |= (byte & 127) << shift
            shift += 7
            if byte < 128:
                break
        last = last + (value >> 1 ^ -(value & 1)) & 0xFFFFFFFF
        return last

    def seen(code):  # 0: the next new corner, 15: a far one, else a recent one
        nonlocal following
        if code == 0:
            following += 1
            return following - 1
        return corners[v - code & 15]
    for i in range(count // 3):
        code = data[1 + i]
        if code < 0xF0:
            a, b = edges[e - 1 - (code >> 4) & 15]
            low = code & 15
            if low < most:
                c = corners[v - 1 - low & 15] if low else seen(0)
                fresh = not low
            else:
                if low == 15:
                    c = far()
                else:
                    c = last = last + (low - (low ^ 3))
                fresh = True
            if fresh:
                corners[v & 15] = c
                v += 1
            pairs = ((c, b), (a, c))
        else:
            if code < 0xFE:
                aux, lead = table[code & 15], 0
            else:
                aux, lead = data[at], 0 if code == 0xFE else 15
                at += 1
                if aux == 0:
                    following = 0
            codes = (lead, aux >> 4, aux & 15)
            wide = code >= 0xFE  # only there does 15 mean a far corner
            found = [0 if wide and k == 15 else seen(k) for k in codes]
            if wide:
                found = [far() if k == 15 else f for k, f in zip(codes, found)]
            for k, f in zip(codes, found):
                if k == 0 or (wide and k == 15):
                    corners[v & 15] = f
                    v += 1
            a, b, c = found
            pairs = ((b, a), (c, b), (a, c))
        for pair in pairs:
            edges[e & 15] = pair
            e += 1
        out += (a, b, c)
    return out


def unfilter(raw: bytearray, kind: str, stride: int) -> bytearray:
    if kind == "EXPONENTIAL":
        words = struct.unpack(f"<{len(raw) // 4}i", raw)
        return bytearray(struct.pack(f"<{len(words)}f", *(
            math.ldexp(((w & 0xFFFFFF) ^ 0x800000) - 0x800000, w >> 24) for w in words)))
    code, top = ("b", 127) if kind == "OCTAHEDRAL" and stride == 4 else ("h", 32767)
    values = list(struct.unpack(f"<{len(raw) // (1 if code == 'b' else 2)}{code}", raw))
    for i in range(0, len(values), 4):
        x, y, z, w = values[i:i + 4]
        if kind == "OCTAHEDRAL":
            z -= abs(x) + abs(y)
            t = min(z, 0)
            x, y = x + (t if x >= 0 else -t), y + (t if y >= 0 else -t)
            scale = top / (math.sqrt(x * x + y * y + z * z) or 1)
            values[i:i + 3] = round(x * scale), round(y * scale), round(z * scale)
        else:
            scale = math.sqrt(0.5) / (w | 3)
            x, y, z, most = x * scale, y * scale, z * scale, w & 3
            for k, part in enumerate((math.sqrt(max(0.0, 1 - x * x - y * y - z * z)), x, y, z)):
                values[i + (most + k & 3)] = round(part * top)
    return bytearray(struct.pack(f"<{len(values)}{code}", *values))


# ---------------------------------------------------------------- reading a .glb

class Glb:
    """A .glb as its JSON document and its accessors as rows of plain floats."""

    def __init__(self, path: Path) -> None:
        data = path.read_bytes()
        if data[:4] != b"glTF":
            raise InputError(f"{path} is not a .glb")
        size = struct.unpack_from("<I", data, 12)[0]
        self.doc = json.loads(data[20:20 + size])
        self.blob = data[28 + size:]
        self.views: dict[int, bytes] = {}
        used = set(self.doc.get("extensionsRequired", ()))
        unknown = used - {"EXT_meshopt_compression", "KHR_mesh_quantization"}
        if unknown:
            raise InputError(f"{path.name} needs {', '.join(sorted(unknown))}")

    def view(self, index: int) -> bytes:
        if index not in self.views:
            entry = self.doc["bufferViews"][index]
            packed = entry.get("extensions", {}).get("EXT_meshopt_compression")
            source = packed or entry
            start = source.get("byteOffset", 0)
            data = self.blob[start:start + source["byteLength"]]
            if packed:
                count, stride = packed["count"], packed["byteStride"]
                if packed["mode"] == "ATTRIBUTES":
                    data = decode_vertices(data, count, stride)
                    if packed.get("filter", "NONE") != "NONE":
                        data = unfilter(data, packed["filter"], stride)
                elif packed["mode"] == "TRIANGLES":
                    order = decode_triangles(data, count)
                    data = struct.pack(f"<{count}{'H' if stride == 2 else 'I'}", *order)
                else:
                    raise InputError(f"meshopt mode {packed['mode']} is not supported")
            self.views[index] = bytes(data)
        return self.views[index]

    def rows(self, index: int) -> list[tuple]:
        """The accessor's items; normalised integers become 0-1 or -1 to 1."""
        entry = self.doc["accessors"][index]
        if "sparse" in entry:
            raise InputError("sparse accessors are not supported")
        code, top = COMPONENTS[entry["componentType"]]
        width = WIDTHS[entry["type"]]
        layout = struct.Struct(f"<{width}{code}")
        view = self.doc["bufferViews"][entry["bufferView"]]
        packed = view.get("extensions", {}).get("EXT_meshopt_compression", view)
        stride = packed.get("byteStride") or layout.size
        data, start = self.view(entry["bufferView"]), entry.get("byteOffset", 0)
        items = [layout.unpack_from(data, start + i * stride) for i in range(entry["count"])]
        if entry.get("normalized") and top != 1:
            return [tuple(max(-1.0, v / top) for v in item) for item in items]
        return items


# ---------------------------------------------------------------- command line

def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog=__doc__.split(
        "\n\n", 1)[1], formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("pack", nargs="?", choices=sorted(PACKS))
    p.add_argument("--archive", help="the .tgz of the pack, already downloaded")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)
    try:
        if args.pack and not args.dry_run:
            ensure(args.pack, args.archive)
    except InputError as exc:
        print(json.dumps({"ok": False, "summary": str(exc)}) if args.json else f"error: {exc}",
              file=sys.stdout if args.json else sys.stderr)
        return 2
    data = {name: {"here": (pack_folder(name) / pack["check"]).is_file(),
                   "folder": str(pack_folder(name)), "url": tarball_url(pack),
                   "megabytes": pack["megabytes"], **notice(name)} for name, pack in PACKS.items()}
    text = "\n".join(f"{k}: {'here' if v['here'] else 'not downloaded'} ({v['megabytes']} MB, "
                     f"{v['licence']}), {v['folder'] if v['here'] else v['url']}"
                     for k, v in data.items())
    print(json.dumps({"ok": True, "summary": text, "data": data}, indent=2) if args.json else text)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
