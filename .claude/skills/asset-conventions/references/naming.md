# Naming

Contents: grammar, prefixes, texture suffixes, audio, per-engine case, examples.

## Grammar

`PREFIX_BaseName_Descriptor_Variant`, following Epic's recommended structure
`[AssetTypePrefix]_[AssetName]_[Descriptor]_[OptionalVariantLetterOrNumber]`.

- `BaseName`: what it is, in PascalCase English (`Lantern`, `HeroKnight`, `CaveWall`).
- `Descriptor`: the map or role (`BaseColor`, `Normal`, `Idle`, `Footstep`).
- `Variant`: `01`, `02` or `A`, `B` for alternatives, never versions or dates.
- ASCII letters, digits and underscores only. No spaces, no hyphens inside names.
- **Godot**: the same words in lowercase snake_case (`t_lantern_basecolor.png`), because the
  Godot style guide asks for snake_case file names and exported packs are case-sensitive.

## Prefixes

Epic's page is the source for the Unreal types it lists; the rest are common practice and apply
to source and exported files in every engine.

| Prefix | Asset | Source |
|---|---|---|
| `SM_` | Static mesh | Epic |
| `SK_` | Skeletal mesh | Epic |
| `SKEL_` | Skeleton | Epic |
| `PHYS_` | Physics asset | Epic |
| `T_` | Texture | Epic |
| `M_` | Material | Epic |
| `MI_` | Material instance | Epic |
| `BP_` | Blueprint | Epic |
| `ABP_` | Animation blueprint | Epic |
| `AS_` | Animation sequence | Epic |
| `AM_` | Animation montage | Epic |
| `BS_` | Blend space | Epic |
| `FXS_` | Niagara system | Epic |
| `WBP_` | Widget blueprint | Epic |
| `LS_` | Level sequence | Epic |
| `SFX_` | Sound effect | common practice |
| `MUS_` | Music | common practice |
| `AMB_` | Ambience | common practice |
| `VO_` | Voice line | common practice |
| `UI_` | UI image or atlas | common practice |
| `SPR_` | 2D sprite or sprite sheet | common practice |
| `TS_` | Tileset | common practice |
| `FNT_` | Font | common practice |
| `MAP_` / `LVL_` | Level or scene (Unreal maps, exported level data) | common practice |

Some teams use `A_` for animation sequences (community style guides). ForjIA uses Epic's `AS_`;
an existing project keeps its own choice, recorded in the game sheet.

Engine-native scenes and scripts follow the engine's code style instead of prefixes:
Godot `player.tscn`, `player.gd`; Unity `Player.prefab`, `Player.cs`.

## Texture suffixes

| Suffix | Content | Colour space |
|---|---|---|
| `_BaseColor` | Albedo / base colour (alpha optional) | sRGB |
| `_Normal` | Tangent-space normal (OpenGL +Y unless the project says DirectX) | linear |
| `_ORM` | R occlusion, G roughness, B metallic | linear |
| `_MaskMap` | Unity HDRP: R metallic, G occlusion, B detail mask, A smoothness | linear |
| `_Roughness`, `_Metallic`, `_AO` | Single channels before packing | linear |
| `_Emissive` | Emission colour | sRGB |
| `_Height` | Displacement / parallax | linear, 16-bit when possible |
| `_Opacity` | Separate alpha | linear |
| `_Mask` | Any custom mask (document channels in the material) | linear |

## Examples

| Engine | File |
|---|---|
| Unreal | `SM_Lantern_01.glb`, `T_Lantern_BaseColor.png`, `T_Lantern_ORM.png`, `SFX_Lantern_Ignite_01.wav` |
| Unity | `SM_Lantern_01.glb`, `T_Lantern_MaskMap.png` (HDRP), `MUS_Harbour_Night.ogg` |
| Godot | `sm_lantern_01.glb`, `t_lantern_basecolor.png`, `t_lantern_orm.png`, `sfx_lantern_ignite_01.wav` |
