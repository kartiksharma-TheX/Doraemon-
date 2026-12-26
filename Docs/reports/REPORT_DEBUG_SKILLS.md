# Debugging skills and the last fixes

24 December 2026. Branch `arena/37edd8f6-doraemon`, commit `57bfa7b`.
Build: https://github.com/kartiksharma-TheX/Doraemon-/actions/runs/51505513123 (all green)

## Installed

| Set | Installed | Failed |
|---|---|---|
| Debugging skills | 13 of 13 | 0 |
| ECC skills, picked one by one | 6 of 6 | 0 |
| ECC commands (`build-fix`, `code-review`, `test-coverage`) | 3 of 3 | 0 |

- `Tools/install-debug-skills.sh` installs them again. It copies only the named folders and clears each one first. The whole ECC repository and `nudarofficial/bug-hunter` are not installed.
- `finding-bugs` has no licence file, so it is used here but not committed. A fresh clone gets it from the script.
- One older skill, `router`, was a dead link and had never loaded. It is fixed, and every build now runs `Tools/check-skills.sh`.
- The five steps are in `AGENTS.md`, so every agent sees them.
- Skills load when a chat starts. Open a new chat to use the new ones by name.

Some skills call for tools that are not on the list: `bug-fix` hands over to `work-loop`, `orch-fix-defect` to `orch-pipeline`, and `security-scan` to `ecc-agentshield`. Their own steps still work.

## The last fix that went through every step: being caught ignored the ten-minute rule

Every catch played the loudest sound in the game and never asked the scare budget. He could catch again after 20 seconds.

| Step | What was done |
|---|---|
| 1. Stop the line | Evidence saved in `Docs/bugs/2026-12-24-catch-ignores-scare-gap.log` |
| 2. A command that fails | `ASecondCatchWithinTenMinutesIsQuiet`, red before the fix. Runs in 10 seconds without Unity |
| 3. Causes | The cause was one call that skipped the budget, seen in the code, so there was nothing to rank. Reading on found a second fault: loading an older save brought the next jumpscare forward |
| 4. Smallest fix, test stays | `ScareBudget.MayStartle` and `KeepGap`, with a test for each |
| 5. Proof in a real build | 64 of 64 tests in both builds, then a real hunt in each |

Measured in the real builds:

| | First catch | Second catch, 25 s later |
|---|---|---|
| Android | loud, -14 dB | quiet, -23 dB |
| Windows | loud, -24 dB | quiet, -31 dB |

The loading fault is proven by its test only. The launch check does not load a save yet.

## Other bugs in the same work

| Bug | State |
|---|---|
| "The opening is silent" | Not a bug. It measures -16 to -31 dB on Android while it plays. Only the still pictures of it are silent |
| He could start inside a sealed house and be stuck | Fixed. Found in a picture from the PC build. The NavMesh needs Unity, so it had no quick failing command first; a test now guards it |
| Test said his run leaves the ground | The test was wrong: a run has a moment with both feet up |

The ground fix before these (`528d197`) was made before the skills were installed, so it did not follow this protocol.

## Not proven yet

Nothing here has run on a real phone. The Android checks use an emulator with OpenGL ES, so frame rate, heat, memory and Vulkan are still open.
