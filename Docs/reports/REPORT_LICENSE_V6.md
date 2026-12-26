# Unity licence report (unity-builder v6)

23 December 2026, branch `arena/37edd8f6-doraemon`

| Item | Value |
|---|---|
| Activation | Unity account sign-in on each run, Personal licence |
| GitHub Secrets | `UNITY_EMAIL` and `UNITY_PASSWORD` only. `UNITY_LICENSE` is not used |
| Action | `game-ci/unity-builder@v6`, `cliVersion: v0.1.85` |
| Unity | 6000.3.31f1 |
| First run where the sign-in worked | [51339570264](https://github.com/kartiksharma-TheX/Doraemon-/actions/runs/51339570264). Both builds then failed on a project setting, not on the licence |
| First fully green run | [51344987686](https://github.com/kartiksharma-TheX/Doraemon-/actions/runs/51344987686): Android 44.5 MB, PC 139.1 MB |

## Is the seat given back?

Yes, as far as the runs show. Every run signs in twice, once for Android and once for PC, and later runs signed in again without a "no seat" error.

- The PC build waits for the Android build, and runs wait for each other, so there is never more than one sign-in at a time.
- A running build is never cancelled, because that would keep the seat.
- If Unity never opens the project, the second build is skipped, so a refused password is not tried again.

If a seat does get stuck, sign out of it at https://id.unity.com.
