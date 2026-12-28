# NOWHERE — The Wish Door — AGENT INSTRUCTIONS (auto-loaded every session)

## What this is
Unity 6000.3.31f1 LTS horror game. Repo kartiksharma-TheX/Doraemon-, branch
arena/37edd8f6-doraemon. PC = HDRP, Android = URP (shared code/assets, split
materials/lighting). Cloud build: GitHub Actions + game-ci/unity-builder@v6 with
UNITY_EMAIL + UNITY_PASSWORD secrets ONLY (never UNITY_LICENSE).

## Read first, every session
1. PROJECT_STATE.md (repo root) — where work stands right now.
2. Drive folder "NOWHERE - Wish Door to Nowhere (Unity Handoff)":
   COORDINATOR_STATUS (latest), then Drive 17 + Drive 18 USER LOCKS.

## Hard rules (never break)
- Drive is the only delivery workspace; every claim needs CI proof.
- One build at a time. Android Medium 4 GB tier first.
- Cutscenes: player has NO control (Drive 18 §4). Story script is locked (Bible v1.0).
- Town must match Hanamori map corner-to-corner (Drive 17 §3); no character
  names/likenesses/logos — names come from data tables.
- Bug protocol: Drive 15 (keep log → read code → root cause → one fix).
- Tool-chain saving: batch tool calls; one task per message; no long
  explanations unless asked; update PROJECT_STATE.md before ending a session.
- Commit + push after every green test and every 30–40 minutes of work; every
  reply ends with the line `last commit: <hash>, pushed: yes/no`.

## Definition of done
Both platforms green in CI + proof files on Drive + honest untested list.

## From the project as it stands in this repository
- For any game-development task, load the `router` skill first and follow the skill it points to. Skills are in `.claude/skills`.
- PC is HDRP and Android is URP. Builds run only in GitHub Actions (`.github/workflows/build.yml`): one push, one build. A commit message with `[skip ci]` starts no build.
- Never commit a Unity licence file, and never print a secret.
- After adding files under `Assets`, run `python3 Tools/meta.py`.
- Every bug follows the five steps below, no exceptions. A failing build is a bug.

## When something is broken

1. `debugging-and-error-recovery`: stop the line. Save the evidence in `Docs/bugs/<date>-<name>.log` and add no features.
2. `diagnosing-bugs`, or `reproduce-my-bug` when it comes and goes: have a command that fails because of the bug before changing any code.
3. `systematic-debugging` or `parallel-debugging`: write down the possible causes, likeliest first, and change one thing per experiment.
4. `bug-fix` and `tdd-workflow`: a failing test, the smallest fix, and the test stays.
5. `scenario-unity-expert` and a build: prove it in the real game.

A bug is fixed only when the command from step 2 passes and the build is green. Until then, say it is not.

Fast checks that need no Unity: `bash Tools/OfflineCheck/run.sh` (rules), `bash Tools/check-skills.sh`, `python3 Tools/check-tour.py <launch folder> <android|pc>`.
