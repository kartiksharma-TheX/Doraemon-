---
name: project-memory
description: Session start/end memory routine. Use at the beginning and end of
  every work session, and whenever resuming after a reset or tool-chain cut.
---
1. START of session: read PROJECT_STATE.md, then AGENTS.md "Read first" list.
   Do not ask the user to repeat context that these files already answer.
2. DURING work: batch tool calls (combine checks in one command); never re-explain
   plans already confirmed; keep explanations under 10 lines unless asked.
3. END of session (or when tool chain is nearly exhausted, BEFORE it runs out):
   update PROJECT_STATE.md — done / in progress / bugs / next 3 actions / CI.
   Commit and push it. If CI ran, record run id + result.
4. AFTER every user-confirmed milestone: copy PROJECT_STATE.md to the Drive
   handoff folder and note the update in the next report.
5. If anything in PROJECT_STATE.md contradicts Drive 17/18 USER LOCKS — the
   locks win; fix the state file, not the locks.

Added by the owner's rules of 2026-12-25 (08:45):
6. DURING work: commit + push after every green test and every 30–40 minutes;
   a commit visible on GitHub is the proof of progress. Every reply ends with
   the line `last commit: <hash>, pushed: yes/no`.
