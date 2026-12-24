# Debugging code under development

Reasoning rules for the root-cause skill. The core is shared with the triage
skills (root cause before fix, one hypothesis at a time); it is copied, not
linked, so each skill stands alone. Keep the copies in sync by hand.

## Root cause before fix

A fix proposed before the cause is known is a guess with side effects. It can
make the symptom go away and leave the cause in place, and it changes the code
you are trying to understand.

A root cause explains the symptom, its timing and its scope. If the candidate
explains the error but not why it started with this commit, or why only one
test fails, it is a contributing factor. Keep looking, or report it as the
best lead.

## The error site is not the cause

Where the code crashed is where the bad value was used, not where it was made.
An empty path that reaches a file call was empty three callers earlier. Fix
where it became wrong. A check at the crash site is worth adding only when the
value can legitimately be bad there, and never instead of the upstream fix.

## Change is the signal

Code that worked and now does not was changed by something: a commit, a
dependency, a config value, data, the environment, the order tests run in.
Finding what changed is usually cheaper than understanding the whole system,
and bisecting needs no theory at all. Start there when a last good state is
known.

## Evidence before theory

When several components are involved, one run with logging at every boundary
shows where the value goes wrong. Reasoning about which component is "probably"
at fault before that run is how sessions spend an hour in the wrong file.

## One hypothesis at a time

Before each test, write the hypothesis, what observation would make it false,
and the one thing you will change or run. Then record a verdict. This prevents
the most expensive failure: changing several things, seeing the test pass, and
not knowing which change did it or whether it will hold.

Prefer the test that can rule a hypothesis out over the one that can only
support it. "The cache returns a stale entry" is ruled out by one run with the
cache disabled. "There is a race somewhere" cannot be ruled out by anything,
so it is not a hypothesis yet.

## Working versus broken

When something similar works, the cause is in the differences. List all of
them before judging any. The one dismissed as irrelevant is often the one.
When following a pattern from elsewhere in the codebase or from documentation,
read the reference fully; a pattern applied from a skim is a common cause on
its own.

## Three failed fixes

One failed fix is information. Three in a row, each uncovering a new problem
somewhere else, mean the model of the system is wrong or the design makes this
class of bug easy. More fixes will not help. Revert them, write down what each
one revealed, and bring that to the user.

## Confidence

- High: the cause is shown by output, a test fails because of it and passes
  with the fix, and it explains timing and scope.
- Medium: the fix works but one of timing or scope is unexplained.
- Low: the symptom is gone and the reason is not understood. Say so; this is
  not fixed.
