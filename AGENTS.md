# For coding agents

For any game-development task, load the `router` skill first and follow the skill it points to.

- Skills are in `.claude/skills`. `Tools/install-skills.sh` installs them again.
- The design documents in the project's Drive folder override every skill. Docs/DECISIONS.md lists what was decided.
- PC is HDRP and Android is URP. Builds run only in GitHub Actions (`.github/workflows/build.yml`): one push, one build.
- Never commit a Unity licence file, and never print a secret.
- After adding files under `Assets`, run `python3 Tools/meta.py`.
