# Methods and touch-ups

Every method here runs with no window, so an agent can paint a model alone.

| Method | Use for | Command |
|---|---|---|
| Paint spec + `paint_wear.py` | Unique props, weapons, vehicles, stylised characters | `forjia blender run skills/texture-painting/scripts/paint_wear.py ...` |
| Free CC0 materials per part | Realistic surfaces (metal, wood, stone) | `free-assets`, then assign per material slot and bake with `blender-uv-bake` |
| Tileable material | Repeating surfaces, jam scope | `materials-procedural` |
| ImageMagick | Decals, logos, colour shifts, seam fixes on the exported PNG | recipes below |

## Paint spec rules

- One part per material slot; name slots for what they are, so the spec reads like a list of
  materials.
- Take base colours from the style guide's palette; keep non-metals between 30 and 240 sRGB.
- Metallic is 0 or 1 per part; mixed values only where wear exposes metal under paint.
- Wear and dirt amounts from the new-or-worn card; heavier wear needs a denser mesh or a bevel.

## ImageMagick recipes

| Task | Command |
|---|---|
| Place a decal at a UV position | `magick base.png decal.png -geometry +412+230 -composite out.png` |
| Decal from SVG | `inkscape logo.svg --export-type=png --export-filename=decal.png -w 128` |
| Shift toward the palette | `magick base.png -dither None -remap palette.png out.png` (stylised only) |
| Warm or cool a whole map | `magick base.png -modulate 100,90,98 out.png` (brightness, saturation, hue) |
| Fill seams (dilate colour) | `magick base.png -morphology Dilate Disk:2 out.png` on a copy, then composite under the original |
| Same size as the set | `magick in.png -resize 1024x1024! out.png` |

## Rules for touch-ups

- Edit base colour, roughness, metallic, AO and emission freely in 2D.
- Do not paint on normal maps. Fix normals by fixing the height or the bake, then re-export.
- Keep the same size and bit depth as the export; save as PNG without colour profile changes.
- Keep alpha only where the engine uses it (opacity, smoothness in Unity's metal-smoothness map).
