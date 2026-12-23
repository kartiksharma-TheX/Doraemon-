#!/usr/bin/env python3
"""Check hand-written URP shaders (.shader) for SRP Batcher compatibility.

    srp_batcher_check.py Assets/Shaders [more files or folders] [--json]

Unity's rule: every material property sits in one constant buffer named `UnityPerMaterial`,
and built-in engine values sit in `UnityPerDraw` (URP's includes declare that one). Shader
Graph output already follows it, so only hand-written `.shader` files are scanned. A file
fails when, in any HLSLPROGRAM (with the HLSLINCLUDE blocks it inherits):
- a non-texture property from the Properties block is not declared inside UnityPerMaterial;
- a property, or a texture's `_ST` / `_TexelSize` vector, is declared as a global uniform
  outside the buffer;
- there is more than one UnityPerMaterial buffer;
- the UnityPerMaterial members differ between passes (the Inspector then reports the shader
  as not compatible; keep one declaration in HLSLINCLUDE, common practice).

Warnings: CGPROGRAM blocks (built-in pipeline style) and a SubShader with no
"RenderPipeline" = "UniversalPipeline" tag.
The Inspector's "SRP Batcher: compatible" line on the shader asset stays the final word.
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import traceback
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

TEXTURE_TYPES = {"2d", "3d", "cube", "2darray", "cubearray", "any"}
PROPERTY = re.compile(r'^\s*(?:\[[^\]]*\]\s*)*([A-Za-z_]\w*)\s*\(\s*"[^"]*"\s*,\s*([A-Za-z0-9]+)')
BLOCK = re.compile(r"\b(HLSLPROGRAM|HLSLINCLUDE|CGPROGRAM|CGINCLUDE)\b(.*?)\bEND(?:HLSL|CG)\b",
                   re.S)
CBUFFER = re.compile(r"(?:CBUFFER_START\s*\(\s*UnityPerMaterial\s*\)|cbuffer\s+UnityPerMaterial"
                     r"\s*\{)(.*?)(?:CBUFFER_END|\})", re.S)
DECL = re.compile(r"^\s*(?:uniform\s+)?(?:float|half|int|uint|bool|fixed|min16float)"
                  r"[1-4]?(?:x[1-4])?\s+([A-Za-z_]\w*)\s*(?:\[[^\]]*\])?\s*;", re.M)


class InputError(Exception):
    pass


def strip_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return re.sub(r"//[^\n]*", "", text)


def properties(text: str) -> dict[str, str]:
    match = re.search(r"\bProperties\s*\{", text)
    if not match:
        return {}
    depth, start = 1, match.end()
    pos = start
    while pos < len(text) and depth:
        depth += {"{": 1, "}": -1}.get(text[pos], 0)
        pos += 1
    found = {}
    for line in text[start:pos - 1].splitlines():
        m = PROPERTY.match(line)
        if m:
            found[m.group(1)] = m.group(2).lower()
    return found


def global_decls(code: str) -> set[str]:
    """Uniform-like declarations at brace depth 0, outside the material buffer."""
    code = CBUFFER.sub("", code)
    out, depth, line = set(), 0, []
    for ch in code:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
        elif depth == 0:
            line.append(ch)
    for m in DECL.finditer("".join(line)):
        out.add(m.group(1))
    return out


def check_file(path: Path) -> tuple[list[str], list[str]]:
    text = strip_comments(path.read_text(encoding="utf-8", errors="replace"))
    props = properties(text)
    values = {n for n, t in props.items() if t not in TEXTURE_TYPES}
    textures = {n for n, t in props.items() if t in TEXTURE_TYPES}
    per_texture = {f"{t}{s}" for t in textures for s in ("_ST", "_TexelSize")}
    problems, warnings = [], []
    blocks = [(m.group(1), m.group(2), m.start()) for m in BLOCK.finditer(text)]
    if any(kind.startswith("CG") for kind, _, _ in blocks):
        warnings.append("CGPROGRAM block: built-in pipeline style; URP shaders use HLSLPROGRAM "
                        "and the URP includes")
    if "UniversalPipeline" not in text:
        warnings.append('no "RenderPipeline" = "UniversalPipeline" tag')
    includes = ""
    layouts = []
    for index, (kind, code, _) in enumerate(blocks):
        if kind.endswith("INCLUDE"):
            includes += code
            continue
        where = f"program {len([1 for k, _, _ in blocks[:index] if k.endswith('PROGRAM')]) + 1}"
        full = includes + code
        buffers = CBUFFER.findall(full)
        if len(buffers) > 1:
            problems.append(f"{where}: {len(buffers)} UnityPerMaterial buffers; keep one")
        members = set()
        for body in buffers:
            members |= {m.group(1) for m in DECL.finditer(body)}
        layouts.append(sorted(members))
        for name in sorted(values - members):
            problems.append(f"{where}: property {name} is not in UnityPerMaterial")
        for name in sorted(global_decls(full) & (values | per_texture)):
            problems.append(f"{where}: {name} is declared outside UnityPerMaterial")
    if len({tuple(layout) for layout in layouts}) > 1:
        problems.append("UnityPerMaterial differs between passes; declare it once in "
                        "HLSLINCLUDE")
    return problems, warnings


def collect(paths: list[str]) -> list[Path]:
    files = []
    for raw in paths:
        p = Path(raw)
        if p.is_dir():
            files += sorted(p.rglob("*.shader"))
        elif p.is_file():
            files.append(p)
        else:
            raise InputError(f"Not found: {p}")
    if not files:
        raise InputError("no .shader files found")
    return files


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SRP Batcher compatibility check for URP.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("paths", nargs="+", help=".shader files or folders")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    report: dict[str, dict] = {}
    try:
        for path in collect(args.paths):
            problems, warnings = check_file(path)
            report[str(path)] = {"problems": problems, "warnings": warnings}
    except (InputError, OSError) as exc:
        ok, code, summary = False, 2, str(exc)
    else:
        bad = [f for f, r in report.items() if r["problems"]]
        ok = not bad
        code = 0 if ok else 1
        summary = (f"{len(report)} shader(s) keep every material property in UnityPerMaterial."
                   if ok else f"{len(bad)} of {len(report)} shader(s) break the SRP Batcher.")
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": {"files": report},
                          "warnings": [], "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for name, row in report.items():
            for line in row["problems"] + [f"warning: {w}" for w in row["warnings"]]:
                print(f"  - {name}: {line}")
    return code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
