# Sources of voice-and-dialogue-audio

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Xbox Accessibility Guideline 104, subtitles and captions:
  https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/104
- Netflix English (USA) Timed Text Style Guide (17 cps children, 20 cps adults, 42 characters):
  https://partnerhelp.netflixstudios.com/hc/en-us/articles/217350977-English-USA-Timed-Text-Style-Guide
- Steamworks Content Survey (AI-generated content disclosure):
  https://partner.steamgames.com/doc/gettingstarted/contentsurvey
- PC Gamer, Steam AI disclosure form update (January 2026):
  https://www.pcgamer.com/software/ai/steam-updates-ai-disclosure-form-to-specify-that-its-focused-on-ai-generated-content-that-is-consumed-by-players-not-efficiency-tools-used-behind-the-scenes/
- Piper (GPL-3.0-or-later engine), voice licensing, commercial-use list and CLI:
  https://github.com/OHF-Voice/piper1-gpl,
  https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/LICENSING.md,
  https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md,
  https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/CLI.md
- Peterson and Barney (1952), vowel resonances used by `voice_babble.py`:
  https://doi.org/10.1121/1.1906875
- Kokoro-82M (Apache-2.0, voices and lang codes): https://huggingface.co/hexgrad/Kokoro-82M,
  https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md
- Chatterbox (MIT, multilingual quickstart, PerTh watermark):
  https://huggingface.co/ResembleAI/chatterbox/blob/main/README.md,
  https://www.resemble.ai/resources/chatterbox-multilingual-v3-tts-with-embedded-watermarking-for-25-languages
- CodeSOTA TTS licence guide (XTTS v2 and F5-TTS weights non-commercial):
  https://codesota.com/guides/tts-models
- Rhubarb Lip Sync (MIT; mouth shapes, recognisers, export formats):
  https://github.com/DanielSWolf/rhubarb-lip-sync and its LICENSE.md
- SAG-AFTRA 2025 Interactive Media Agreement, summary of digital replica consent:
  https://fkks.com/passle-post/new-sag-aftra-2025-interactive-media-agreement-approved-by-members/
- FFmpeg filters (highpass, afftdn, adeclick, deesser, acompressor, loudnorm):
  https://ffmpeg.org/ffmpeg-filters.html (checked against `ffmpeg -filters`, FFmpeg 6.1)
- SoX effects (`highpass`, `noiseprof`, `noisered`, `compand`): https://sox.sourceforge.net/sox.html
- Godot, internationalizing games (Remaps):
  https://docs.godotengine.org/en/stable/tutorials/i18n/internationalizing_games.html
- Unity Localization, LocalizedAudioClip:
  https://docs.unity3d.com/Packages/com.unity.localization@1.5/api/UnityEngine.Localization.LocalizedAudioClip.html
- Unreal Engine, asset localization (Dialogue Waves) and Subtitles and Closed Captions plugin:
  https://dev.epicgames.com/documentation/en-us/unreal-engine/asset-localization-in-unreal-engine,
  https://dev.epicgames.com/documentation/unreal-engine/subtitles-and-closed-captions-plugin-in-unreal-engine
- O3DE MiniAudio gem:
  https://docs.o3de.org/docs/user-guide/gems/reference/audio/miniaudio/miniaudio/
- CRYENGINE Audio Translation Layer:
  https://www.cryengine.com/docs/static/engines/cryengine-3/categories/1114113/pages/15749361
- Last verified: 2026-12-18 for Kokoro and Chatterbox; 2026-12-17 (Piper piper1-gpl docs, Rhubarb master README and licence, Steamworks
  Content Survey, XAG 104, Netflix style guide, Unreal Engine 5.9 docs, FFmpeg 6.1 filters).
