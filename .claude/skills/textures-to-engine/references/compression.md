# Texture compression

Contents: formats and bit rates · which format per map · per engine · KTX2 for web · memory
arithmetic.

## Formats and bit rates

| Format | Channels | Bits per pixel | Use |
|---|---|---|---|
| BC1 (DXT1) | RGB (1-bit alpha) | 4 | Opaque colour when memory is tight |
| BC3 (DXT5) | RGBA | 8 | Legacy colour + alpha |
| BC4 | R | 4 | Single-channel masks, height |
| BC5 | RG | 8 | Normal maps (Z reconstructed in the shader) |
| BC7 | RGB(A) | 8 | High-quality colour and packed masks on desktop/console |
| ASTC 4×4 | RGBA | 8.00 | Mobile: normals, UI, hero textures |
| ASTC 6×6 | RGBA | 3.56 | Mobile default |
| ASTC 8×8 | RGBA | 2.00 | Mobile: distant, large, low-detail |
| ETC2 | RGB(A) | 4 / 8 | Older Android, WebGL 2 fallback |
| KTX2 + Basis UASTC | RGBA | 8 (before supercompression) | Web/glTF; transcodes to BC7/ASTC/ETC at load |
| KTX2 + Basis ETC1S | RGB(A) | about 1–2 | Web/glTF when download size matters more than quality |

ASTC always uses 128-bit blocks; the block footprint sets the bit rate (128 / pixels per block).

## Which format per map

| Map | Desktop | Mobile | Colour space |
|---|---|---|---|
| Base colour (opaque) | BC7 (BC1 if tight) | ASTC 6×6 | sRGB |
| Base colour + alpha | BC7 | ASTC 6×6 or 4×4 | sRGB |
| Normal | BC5 | ASTC 4×4 or 5×5 | Linear |
| ORM / masks | BC7 (BC1 acceptable) | ASTC 6×6 | Linear |
| Single mask / height | BC4 | ASTC 6×6 (or 8×8) | Linear |
| UI | BC7 or uncompressed | ASTC 4×4 or uncompressed | sRGB |
| Pixel art | Uncompressed / lossless | Uncompressed / lossless | sRGB |

## Per engine

- **Godot 4**: Import dock > Compress > Mode: VRAM Compressed (3D), Lossless (2D/pixel art,
  UI). Normal Map: Enable for normal maps. High Quality uses BC6H/BC7 on desktop and ASTC on
  mobile. Project Settings > Rendering > Textures enables ETC2/ASTC import for mobile targets.
- **Unity**: Texture Importer: Texture Type (Default, Normal map, Sprite), sRGB (Color Texture)
  on/off, Generate Mip Maps, Max Size, Compression (Automatic picks the platform format;
  override per platform to BC7 or ASTC block size), Crunch only for download size.
- **Unreal**: Texture editor > Compression Settings: Default (BC1/BC3), Normalmap (BC5),
  Masks (no sRGB), Grayscale, BC7, UserInterface2D; sRGB checkbox; Mip Gen Settings; Texture
  Group sets LOD bias and streaming. Android uses ASTC per Project Settings.
- **O3DE**: Asset Processor image presets (Albedo, Normals, ReflectanceMask...) chosen from file
  suffixes or the Texture Settings editor; check O3DE's preset list for the installed version.

## KTX2 for web and custom engines

```bash
forjia texture compress art/textures/crate/crate_albedo.png --format ktx2 --out web/crate_albedo.ktx2
forjia texture compress art/textures/crate/crate_normal.png --format ktx2 --normal-map --out web/crate_normal.ktx2
forjia texture compress art/textures/crate/crate_orm.png --format astc --out mobile/crate_orm.astc
```

`forjia` uses `toktx` (UASTC, zstd level 18, mipmaps, sRGB transfer for colour or normal mode)
or `basisu` as a fallback, and `astcenc` 6×6 medium for ASTC. `--format bc7` writes UASTC KTX2,
which runtimes transcode to BC7 on desktop GPUs. In glTF, KTX2 textures need the
`KHR_texture_basisu` extension in the file (glTF-Transform or gltfpack can rewrite a `.glb` to
use them).

## Memory arithmetic

Memory = width × height × bits per pixel / 8 × 1.33 (full mip chain).

| Texture | Uncompressed RGBA8 | BC7 / ASTC 4×4 | ASTC 6×6 | BC1 / BC4 |
|---|---|---|---|---|
| 1024² | 5.3 MiB | 1.3 MiB | 0.6 MiB | 0.7 MiB |
| 2048² | 21.3 MiB | 5.3 MiB | 2.4 MiB | 2.7 MiB |
| 4096² | 85.3 MiB | 21.3 MiB | 9.5 MiB | 10.7 MiB |

`forjia budget` reports uncompressed PNG memory; divide by 4 (BC7) to 8 (BC1) for an estimate
of GPU memory after compression.
