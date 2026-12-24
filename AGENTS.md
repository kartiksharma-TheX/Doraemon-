# For coding agents

For any game-development task, load the `router` skill first and follow the skill it points to.

- Skills are in `.claude/skills`. `Tools/install-skills.sh` installs them again.
- The design documents in the project's Drive folder override every skill. Docs/DECISIONS.md lists what was decided.
- PC is HDRP and Android is URP. Builds run only in GitHub Actions (`.github/workflows/build.yml`): one push, one build.
- Never commit a Unity licence file, and never print a secret.
- After adding files under `Assets`, run `python3 Tools/meta.py`.

## When something is broken

Every bug, no exceptions. A failing build is a bug.

1. `debugging-and-error-recovery`: stop the line. Save the evidence in `Docs/bugs/<date>-<name>.log` and add no features.
2. `diagnosing-bugs`, or `reproduce-my-bug` when it comes and goes: have a command that fails because of the bug before changing any code.
3. `systematic-debugging` or `parallel-debugging`: write down the possible causes, likeliest first, and change one thing per experiment.
4. `bug-fix` and `tdd-workflow`: a failing test, the smallest fix, and the test stays.
5. `scenario-unity-expert` and a build: prove it in the real game.

A bug is fixed only when the command from step 2 passes and the build is green. Until then, say it is not.

Fast checks that need no Unity: `bash Tools/OfflineCheck/run.sh` (rules), `bash Tools/check-skills.sh`, `python3 Tools/check-tour.py <launch folder> <android|pc>`.
