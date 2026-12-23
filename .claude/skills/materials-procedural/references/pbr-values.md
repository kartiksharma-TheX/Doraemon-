# PBR values and checks

## Channels

| Channel | Meaning | Colour space | Typical storage |
|---|---|---|---|
| Base colour (albedo) | Diffuse colour for non-metals, reflectance colour for metals; no lighting, no shadows | sRGB | RGB(A) |
| Metallic | 0 dielectric, 1 metal | Linear | Grayscale or packed (B of ORM) |
| Roughness | 0 mirror, 1 fully rough | Linear | Grayscale or packed (G of ORM); Unity uses smoothness = 1 − roughness |
| Normal | Surface direction detail, tangent space | Linear | RGB, OpenGL Y+ unless the engine wants Y− |
| Ambient occlusion | Small-scale cavity darkening | Linear | Grayscale or packed (R of ORM) |
| Height | Parallax or displacement | Linear | Grayscale, 16-bit preferred |
| Emission | Light the surface gives off | sRGB | RGB |

## Value ranges

Limits from the Adobe PBR Guide: non-metal base colour not under 30–50 sRGB and not over 240
sRGB; metal reflectance 70–100 %, about 180–255 sRGB. The per-material rows are approximate,
common practice.

| Material | Base colour (sRGB) | Metallic | Roughness |
|---|---|---|---|
| Charcoal, asphalt (darkest dielectrics) | 30–60 | 0 | 0.7–1.0 |
| Concrete, stone | 100–180 | 0 | 0.6–0.95 |
| Wood | 70–180 (tinted) | 0 | 0.4–0.9 |
| Fresh snow (brightest dielectric) | ≤ 240 | 0 | 0.6–0.9 |
| Polished metal (steel, aluminium) | 180–245 | 1 | 0.05–0.35 |
| Gold, copper | coloured, high values | 1 | 0.1–0.4 |
| Rust | 60–120 (brown) | 0 (rust is not metal) | 0.7–1.0 |
| Painted metal | paint colour | 0 where paint, 1 where chipped | paint 0.3–0.7 |

Stylised art may push saturation, but keep the brightness limits: values near 0 or 255 in base
colour break lighting in every PBR engine.

## Quick checks without extra tools

- Open the base colour PNG and sample a few typical pixels: none should be below ~30 or above
  ~240 for non-metals.
- Metallic should look like a mask: black and white areas with soft edges only at transitions.
- Roughness should not be a flat grey; it should follow the detail.
- The normal map's average colour is close to (128, 128, 255).

If Pillow is installed (`uv tool install --force 'forjia[images]'`), the agent can compute the
average and 1st/99th percentile values of a map in a few lines of Python to check these ranges.
