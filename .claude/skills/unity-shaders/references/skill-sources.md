# Sources of unity-shaders

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Unity manual, "Make a URP shader compatible with the SRP Batcher" (UnityPerMaterial and
  UnityPerDraw):
  https://docs.unity3d.com/Manual/urp/shaders-in-universalrp-srp-batcher.html
- Unity manual, "SRP Batcher materials compatibility" (Inspector status):
  https://docs.unity3d.com/Manual/SRPBatcher-Materials.html
- Unity manual, "Declare shader keywords" (`shader_feature`, `multi_compile`, `_local`).
- Unity Shader Graph documentation, "Custom Function Node" (File mode, precision suffixes).
- Unity manual, "Upgrade to Unity 6.1" (`_CLUSTER_LIGHT_LOOP` replaces `_FORWARD_PLUS`).
- Last verified: 2026-12-19 against Unity 6.3 LTS documentation. `srp_batcher_check.py` is
  tested on fixtures; the Inspector stays the final word.
