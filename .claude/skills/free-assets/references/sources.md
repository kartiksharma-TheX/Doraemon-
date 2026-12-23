# Free asset sources

Every source here can be used by an agent with no browser window and no account, except where a
free API key is noted. Licences change: re-read the asset's page or API record when downloading.

| Source | What | Licence | How an agent gets it |
|---|---|---|---|
| Poly Haven | PBR textures, HDRIs, 3D models | CC0 | API, `fetch_free_assets.py polyhaven` |
| ambientCG | PBR materials, HDRIs, decals, models | CC0 | API, `fetch_free_assets.py ambientcg` |
| Freesound | Sound effects and ambiences | Mixed; filter to CC0 | API with a free key (`FREESOUND_API_KEY`) |
| VCSL, VSCO 2 Community Edition | Recorded instruments, note by note, to play a written score with real sound | CC0 | GitHub: `sgossner/VCSL`, `sgossner/VSCO-2-CE` |
| ESC-50 | 2,000 clips of 5 s from Freesound: animals, weather, bells, crowds, machines | Per clip, in its `LICENSE`: use the ones marked `[CC0]` | GitHub: `karolpiczak/ESC-50`; no key |
| Kenney | 2D sprites, UI packs, 3D kits, audio | CC0 | Direct ZIP download from each pack page on kenney.nl |
| Quaternius | Low-poly 3D models and characters | CC0 | Direct ZIP download from quaternius.com; 80 of its animated creatures come through `creature_model.py` (`model-sourcing`) |
| MakeHuman | Realistic human body, clothes, hair, skins | CC0 | Through `human_model.py` (`model-sourcing`) |
| Open Source 3D Assets | GLB models in a JSON registry (Polygonal Mind collections) | CC0 per collection; read `license` in `projects.json` | `fetch_free_assets.py search registry` and `get registry`; raw GitHub URLs |
| Mesh2Motion | Animation library for human and animal skeletons, auto-rig tool | CC0 animations, MIT code | Animations from its GitHub repository; the rig tool runs in a browser or a desktop build, so a person uses it |
| game-icons.net | 4,000+ SVG and PNG game icons | CC BY 3.0: credit "Lorc, Delapouite and contributors" | ZIP download from the site; credit in `THIRD_PARTY_NOTICES.md` |
| EmberGen free VDBs | Smoke, fire and explosion simulations | CC0 | Download page; render to a flipbook in Blender for engines without VDB (`vfx`) |
| OpenGameArt | 2D, 3D, music, sound | Mixed per asset | Only assets marked CC0; read the licence field on the page |
| Godot Asset Library | Engine add-ons and demos | Mixed, mostly MIT | `forjia setup` for add-ons it lists; others by Git |

## Reusable code

Not only assets: start from free code when it already does the job, and record it in
`docs/assets.csv` (type `other`) and `THIRD_PARTY_NOTICES.md` with its licence. Read the licence
of each file: an MIT or CC0 file may be copied into the game; a GPL file binds the whole game to
the GPL, so read it as a reference only.

| Source | What | Licence |
|---|---|---|
| Godot demo projects (github.com/godotengine/godot-demo-projects) | Official 2D and 3D gameplay and rendering demos | MIT |
| Godot Shaders (godotshaders.com) | Community 2D and 3D shaders | Per shader: CC0, MIT or GPLv3 |
| Clearwater (github.com/Aureliengmz/clearwater) | Single-file WebGL2 water with caustics | MIT |
| Tidewater (github.com/dgreenheck/tidewater) | WebGPU ocean, clouds and sky for three.js | MIT |
| Keijiro's repositories (github.com/keijiro) | Unity VFX Graph and shader experiments | MIT or Unlicense |
| Effekseer (effekseer.github.io) | Particle editor and runtimes for Unity, Unreal, Godot and the web | MIT |

## Needs a person, use only when they agree

These are free but need an account, a window or a large GPU, so a one-shot run never waits on
them. Offer them at kickoff; use their output when the person provides it.

| Source | Why not automatic | Licence note |
|---|---|---|
| Mixamo | Adobe account and a browser | Free for games; the raw files may not be redistributed on their own |
| AccuRIG | Desktop app with a window | Freeware; read its terms for the rigged output |
| Sonniss GDC bundle | Many gigabytes, manual download | Royalty-free with no credit; the licence forbids AI training, so never feed it to a model |
| TRELLIS.2, SkinTokens | Need a large GPU (`local-ai-runtime`) | MIT; the output is the game's own |

## Rules

- Record every asset in `docs/assets.csv` with source `external`, the licence id, author and
  URL, even CC0, so the release check can prove where it came from.
- Refuse `-NC` (non-commercial) and `-ND` (no derivatives) licences for a game that is sold or
  edited.
- CC-BY and CC-BY-SA need the author in `THIRD_PARTY_NOTICES.md`; CC-BY-SA also asks that
  changed versions keep the same licence, which can bind the game's own art.
- Do not scrape a site that offers no API or direct download; prefer a source that does.

## Freesound

Get a key once at https://freesound.org/apiv2/apply (a free account is needed, so it belongs
to the kickoff, never the middle of a run). The script searches with
`filter=license:"Creative Commons 0"` and downloads the high-quality preview (OGG or MP3),
which token authentication allows; the original file needs OAuth2 and a person's login.

## Poly Haven

Asks clients to send a User-Agent that names them and, for products built on the live API, a
"Powered by Poly Haven" credit. A game that ships downloaded files needs no credit (CC0).
