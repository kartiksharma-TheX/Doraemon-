# Building the repro

Read this in step 1 when no failing test exists yet. The repro is one command
that fails because of this bug and would pass once it is fixed.

## Ways to build one

Try them roughly in this order; take the first that reaches the bug.

1. **A failing test** at whatever level reaches the bug: unit, integration or
   end to end.
2. **A request script**: `curl` or a short HTTP script against a local dev
   server, checking the status and the body.
3. **A CLI run** with a fixture input, comparing the output with a known good
   copy.
4. **A headless browser script** (Playwright or similar) that drives the page
   and checks the DOM, the console or the network.
5. **A replayed capture**: save a real request, payload or event log to a
   file and feed it through the code path on its own.
6. **A throwaway harness**: start the smallest part of the system that holds
   the bug (one service, stand-ins for its dependencies) and call the failing
   path directly.
7. **A random-input loop**: when the output is wrong only sometimes, run many
   generated inputs and keep the ones that fail.
8. **A bisect harness**: when it broke between two known states (a commit, a
   dataset, a version), script "start at state X, check, report" so
   `git bisect run` can drive it.
9. **Old against new**: run the same input through the two versions or the
   two configs and compare the outputs.
10. **A person in the loop**, last. See below.

## Make it better before using it

- Faster: cache the setup, skip startup the bug does not need, run one test
  and not the file.
- Sharper: check the specific symptom (the error text, the wrong value), not
  "it exited non-zero".
- Steadier: pin the clock, seed the random generator, use a private temp
  folder, cut the network.

A repro that takes thirty seconds and fails some of the time is barely better
than none. Two seconds and the same verdict every run is the target.

## A person in the loop

When only a human can trigger the bug (a click in a real browser, a device, a
login the agent must not hold), write a short script that prompts them step
by step and prints what they observed, so each run is the same and the
answers come back as text. Save it in the scratchpad, not the repo, and ask
the user to run it in their own terminal.

```bash
#!/usr/bin/env bash
# Repro with a person in the loop. Edit the steps; the user runs it.
set -euo pipefail

step() {      # show an instruction, wait for Enter
  printf '\n>>> %s\n' "$1"
  read -r -p "    [Enter when done] " _
}

capture() {   # ask a question, store the answer in the named variable
  local var="$1" question="$2" answer
  printf '\n>>> %s\n' "$question"
  read -r -p "    > " answer
  printf -v "$var" '%s' "$answer"
}

step "Open http://localhost:3000 and sign in."
capture FAILED "Click Export. Did it show an error? (y/n)"
capture MESSAGE "Paste the error text, or 'none':"

printf '\n--- Captured ---\n'
printf 'FAILED=%s\nMESSAGE=%s\n' "$FAILED" "$MESSAGE"
```

Signing in stays a `step`, never a `capture`: the script prints what it
captures, so it must never capture a password or a token.
