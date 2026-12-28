# Sources of free-assets

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Poly Haven API (base URL, `/assets`, `/info/{id}`, `/files/{id}`, CC0, credit "Powered by
  Poly Haven" when building on the live API): https://github.com/Poly-Haven/Public-API and
  https://api.polyhaven.com/api-docs/swagger.json
- ambientCG API v3 (`/api/v3/assets`, `q`, `type`, `include=downloads`):
  https://docs.ambientcg.com/api/v3/assets/
- Freesound API (`/apiv2/search/`, filterable `license` with value "Creative Commons 0",
  `fields`, page size up to 150, `preview-hq-ogg`/`preview-hq-mp3`, OAuth2 only for the
  original download): https://freesound.org/docs/api/resources_apiv2.html
- Open Source 3D Assets registry (`data/projects.json` with a licence per collection,
  `data/assets/<id>.json` with `model_file_url`, raw GitHub URLs, CC0 metadata):
  https://github.com/ToxSam/open-source-3D-assets (AGENTS.md and README), fetched live on
  2026-12-20.
- Creative Commons CC0 1.0: https://creativecommons.org/publicdomain/zero/1.0/
- Last verified: 2026-12-18 (documentation only; the live APIs were not reachable from the
  authoring machine, so the scripts are tested against recorded responses).
