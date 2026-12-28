---
name: localization
description: >
  Makes a game ready for other languages from day one: every player-facing string in a string
  table with keys and context, whole sentences with named placeholders and plural rules instead
  of concatenation, room for text expansion, pseudo-localisation to catch problems early, fonts
  with the needed glyphs, right-to-left layouts and voice-over planning. A script checks the
  table and prints pseudo-text. Use for translations, "add Spanish", subtitles in other
  languages, text that overflows or hard-coded strings. Not for writing the dialogue itself (use
  dialogue-writing) or HUD layout (use ui-hud-design).
---

# Localization

Deliver a game whose text can be translated without touching code or breaking layouts: a string
table with keys, context and length limits, placeholders that survive translation, a pseudo-locale
that proves every visible string comes from the table and fits, fonts that cover the target
languages, and a translator kit. Retrofitting this late costs far more than starting with it.

## When to use

- At project start (set up string tables before the first UI text).
- Adding a language, sending text to translators, or importing translations.
- Text overflows, shows as boxes (missing glyphs), appears untranslated, or reads wrong because
  sentences were glued together.
- Planning voice-over in several languages, or right-to-left languages (Arabic, Hebrew).

**Not this skill:** writing dialogue and barks (`dialogue-writing`); branching dialogue systems
(`dialogue-systems` upstream); HUD hierarchy and sizing (`ui-hud-design`); subtitles presentation
rules (`accessibility`); store-page text and release (`release-checklist`).

## Inputs

- `game.yaml` (`targets`, `scope`); the engine's localisation system (Godot translations from CSV or
  gettext PO and `tr()`; Unity Localization package; Unreal Localization Dashboard).
- Existing UI and dialogue files.
- `.forjia/decisions.json`: read it first; ask only the cards in Decision points not recorded
  there. Decide the key scheme, table format and checks yourself.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Which languages at launch? | English only, ready for more later (string table from day one) / a few big Latin-script languages (e.g. French, German, Spanish, Portuguese) / also languages with other scripts (Russian, Chinese, Japanese, Arabic; needs new fonts, Arabic needs mirrored menus) | *Always*, before step 1 |
| What happens to recorded voices in other languages? | keep the original voices with subtitles in every language / record new voices per language (cost per line and per language) / no recorded voices | *Always*, before step 9, when the game has voice |
| Who translates? | professional translators with the kit / fans or volunteers, reviewed by a native speaker / machine translation reviewed by a native speaker | before step 9 |

## Workflow

1. **Create the string table** (ask the languages card first) from [the
   template](assets/strings.csv) in the engine's format (CSV is read by Godot and converts easily
   for Unity and Unreal): `key`, `context`, `max_chars`, the source language column, one column per
   target language.
2. **Route every visible string through the table** (Godot `tr("menu.play")`, Unity
   `LocalizedString`, Unreal `FText` with `LOCTEXT`/`NSLOCTEXT`); no literal text in scenes or code.
3. **Write whole sentences with named placeholders**: `"You picked up {item}."`, never
   `"You picked up " + item + "."`; use the engine's plural support (CLDR categories) for counts.
   See [i18n rules](references/i18n-rules.md).
4. **Give context and limits**: who speaks, where it appears, what each placeholder is, and the
   maximum characters the layout allows (`max_chars`).
5. **Design layouts for expansion**: containers that size to content, at least ~30 % spare width
   for long text and more for short labels (W3C/IBM table in the reference).
6. **Run the checker**: `python scripts/check_strings.py data/strings.csv`; fix duplicates, fragments,
   placeholder mismatches and overflows.
7. **Pseudo-localise**: `python scripts/check_strings.py data/strings.csv --pseudo >
   data/strings_pseudo.csv`, load it as a test locale, play every screen and capture them
   (`forjia engine capture`). Text without brackets or accents is hard-coded; cut brackets mean
   clipping.
8. **Choose fonts** that cover every target script (Latin with accents, Cyrillic, CJK, Arabic) with
   fallbacks; test RTL mirroring if needed.
9. **Prepare the translator kit** (ask the voices and translators cards) with [the kit
   brief](assets/loc-kit-brief.md): the table, context, glossary, character names, screenshots per
   string group.
10. **Import translations**, re-run the checker with `--require-complete`, capture every screen in
    every language, and get a native speaker to review in context (linguistic QA).

## Defaults

| Item | Default | Source |
|---|---|---|
| String storage | string table from day one; keys like `area.object.purpose` | common practice |
| Sentences | whole sentences with named placeholders; no concatenation | common practice; W3C Internationalization |
| Plurals | CLDR plural categories (zero, one, two, few, many, other) via the engine | Unicode CLDR |
| Expansion room | ~30 % for sentences; 200–300 % for labels of 10 characters or fewer | common practice; W3C, Text size in translation (IBM figures) |
| Pseudo-locale | accents, ~30 % padding, brackets; run before any translation | common practice |
| Fonts | cover all target scripts, with fallback fonts | common practice |
| RTL | mirrored layout and bidirectional text for Arabic and Hebrew | W3C Internationalization |
| Voice | record from a locked script with context, timing and character notes; subtitles in every language | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Strings in a table and `tr()` anyway (it costs minutes); one language shipped. |
| indie | Table with context and limits, pseudo-locale pass each milestone, 3–5 languages by text, native review in context. |
| aa | Localisation kit with glossary and screenshots, translation management tool, LQA pass per language, VO in main languages, RTL if targeted. |
| aaa | Loc team and vendors, continuous localisation from day one, VO in many languages with lip sync, cultural review, platform rating text per region. |

## Review gate

| Check | Artifact | Pass |
|---|---|---|
| Table valid | `python scripts/check_strings.py data/strings.csv --json` (add `--require-complete` before release) | exit 0 |
| No hard-coded or clipped text | `forjia engine capture` of every screen with the pseudo-locale | every visible string has brackets and accents; no cut-off bracket |
| Each language fits | captures of every screen per language | no overflow, no missing glyph boxes |
| Native review | LQA notes from a native speaker per language | no open severity 3–4 issue |

## Gotchas

- **Concatenated sentences** (`"You found " + n + " coins"`) → word order breaks in most languages →
  one string with placeholders and plural forms.
- **Text in images or textures** → cannot be translated → separate text from art.
- **Strings without context** ("Close": a door or a menu?) → wrong translations → context column.
- **Buttons sized to English** → German, French, Russian overflow → containers and `max_chars`.
- **Fonts without the glyphs** → boxes (tofu) in Polish, Turkish, Cyrillic, CJK → font coverage and
  fallbacks, checked in captures.
- **Uppercasing in code** → wrong for Turkish dotted i and German ß → store the intended case.
- **Hard-coded number and date formats** → "1,000.5" reads wrong in many locales → the engine's
  locale formatting.
- **Gendered or plural assumptions** → wrong agreement → placeholders with context; plural rules.
- **Translating at the end** → no time to fix layouts → pseudo-localise from the first UI.
- **"Which languages?" as an open question** → a non-expert stalls → ask a card with concrete
  language groups and what each costs, plus "Other".
- **Voice recorded before the script is final** → expensive re-records → lock the script first.

## Resources

- [i18n rules](references/i18n-rules.md): read at steps 3–8 for keys, placeholders, plurals,
  expansion figures, pseudo-localisation, fonts, RTL, formats and voice-over.
- [String table template](assets/strings.csv): copy at step 1.
- [Translator kit brief](assets/loc-kit-brief.md): fill at step 9.
- `scripts/check_strings.py`: run at steps 6, 7 and 10. `--help`, `--json`, `--pseudo`,
  `--require-complete`; exit 0 pass, 1 problems, 2 bad input.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `ui-art-direction`: fonts and fallbacks that cover every language; `menu-system`,
  `settings-and-options`: the menu and setting labels to translate.
- `audio-mix`: VO loudness per language.
- `voice-and-dialogue-audio`: recording voices per language, voice folders, subtitle cues and
  lip sync per language.
