# Internationalisation rules

Contents: keys and context; placeholders; plurals and gender; text expansion; pseudo-
localisation; fonts and scripts; right-to-left; formats; voice-over and subtitles; engines.

## Keys and context

- Keys describe place and purpose, not content: `menu.main.play`, `hud.ammo.count`,
  `quest.q01.reward`. Changing the English text must not change the key.
- One string per meaning: "Close" for a door and "Close" for a menu are two keys.
- Context column: where it appears, who says it, tone, what each placeholder holds, and any length
  limit. Add a screenshot reference for UI strings.

## Placeholders

- Named placeholders (`{item}`, `{count}`) over positional ones so translators can reorder them.
- Never build sentences from fragments: word order, gender and case differ between languages.
- Keep markup out of strings where possible; when needed (`[b]...[/b]`), tell translators.
- The checker compares placeholders between source and each translation; a missing `{count}` shows
  a broken number at runtime.

## Plurals and gender

- Languages have up to six plural forms (CLDR categories: zero, one, two, few, many, other).
  English has two; Arabic uses all six; Russian and Polish use one, few, many, other.
- Use the engine's plural support (Godot `tr_n()`, gettext plural forms; Unity Smart Strings plural
  formatter; Unreal `FText` plural syntax) instead of `if count == 1`.
- Gendered languages need the gender of placeholders' referents: provide variants or rewrite the
  sentence to avoid agreement ("Item obtained: {item}").

## Text expansion

W3C's "Text size in translation", citing IBM guidelines, gives average expansion from English to
European languages by source length:

| English source length | Expansion |
|---|---|
| up to 10 characters | 200–300 % |
| 11–20 | 180–200 % |
| 21–30 | 160–180 % |
| 31–50 | 140–160 % |
| 51–70 | 151–170 % |
| over 70 | 130 % |

Short labels grow the most. About 30 % extra for full sentences is a common planning figure. Chinese
and Japanese are shorter in characters but each glyph is about twice as wide; Thai and some scripts
need more vertical space (diacritics above and below), so line height must not be tight.

## Pseudo-localisation

A generated test language that exposes problems before translation:

- Accented letters (`Séttîñgs`) show font coverage and that the text comes from the table.
- Padding (~30 %) shows clipping.
- Brackets at both ends (`[...]`) show truncation and concatenation (a fragment shows as two
  bracketed pieces in one sentence).

Run every screen with the pseudo-locale each milestone and capture them.

## Fonts and scripts

- Check that each font covers the target scripts; use fallback fonts per script.
- CJK fonts are large; load per language or use dynamic font atlases.
- Line breaking differs (no spaces in Chinese and Japanese; Thai needs dictionary breaking); use the
  engine's advanced text shaping.
- Never uppercase or lowercase strings in code; casing rules differ (Turkish İ/ı, German ß).

## Right-to-left

- Arabic and Hebrew read right to left: mirror the layout (back buttons, progress bars, list
  alignment), keep numbers and Latin words left-to-right inside RTL text (bidirectional text).
- Arabic letters change shape by position; the engine needs text shaping (Godot's advanced text
  server, Unity TextMeshPro with RTL support or a plugin, Unreal's text shaping).
- Do not mirror things tied to the world (a clock, a map's compass).

## Formats

Numbers, decimals, thousands separators, dates, times, currencies and units follow the locale; use
the engine's or the platform's formatting functions with the player's locale.

## Voice-over and subtitles

- Lock the script before recording; include context, emotion, pronunciation of names and timing
  limits per line (for lip sync or cutscene length).
- Subtitles in every supported language, timed to the localised audio, presentation per
  `accessibility` (two lines, speaker names).
- Translated VO lines often run longer; leave room in cutscene timing or allow scaling.

## Engines

- **Godot**: translations imported from CSV or gettext PO; `tr()`, `tr_n()`; Project Settings →
  Localization; pseudo-localisation settings are built in for testing.
- **Unity**: Localization package (string tables, Smart Strings, pseudo-locale support).
- **Unreal**: `FText`, `LOCTEXT`/`NSLOCTEXT`, Localization Dashboard to gather and export PO files.
- The engine skill holds the exact setup; this file holds the rules.
