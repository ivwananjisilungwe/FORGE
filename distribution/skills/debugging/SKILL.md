---
name: Debugging
description: Find and fix the root cause of a failure — reproduce, localise, hypothesise, confirm, fix at the correct layer, and prove it with a regression test. Use for bugs, failing tests, crashes, flaky behaviour and unexpected output.
---

# Debugging

## Procedure

1. **Capture the failure.** Exact command, input, environment, version, error
   text, stack trace, log lines. Quote it — do not paraphrase.
2. **Reproduce.** Make it fail on demand. If you cannot, narrow the conditions
   (data, timing, platform, config) and say what remains unreproduced.
3. **Localise.** Which layer? Which input? Which change? Use `git log -S`,
   `git bisect`, `git blame`, logging, breakpoints, and minimal inputs.
4. **Hypothesise.** Write 2–3 candidate causes and the cheapest observation that
   separates them. Test one at a time.
5. **Confirm the mechanism.** Explain the causal chain: state, ordering, missing
   guard, wrong assumption. "It works now" is not a root cause.
6. **Fix at the correct layer.** The smallest change that removes the cause.
   Never: swallow the exception, widen a timeout, disable a test, add a retry over
   an unknown error, cast the type, or guard the symptom.
7. **Regress.** Add a test that fails before the fix and passes after.
8. **Verify.** Re-run the original reproduction, the regression test, and the
   neighbouring tests. Check for a second masked failure.

## Common traps

| Symptom | Wrong fix | Look instead at |
|---|---|---|
| Intermittent failure | retry loop | shared state, ordering, async timing, clock |
| Null/undefined crash | optional chaining everywhere | why the value is absent; contract |
| Slow endpoint | cache | query plan, N+1, payload size, blocking I/O |
| Works locally, fails in CI | skip in CI | env vars, versions, filesystem case, timezone |
| Test passes alone, fails in suite | randomise order | leaked state, DB fixtures, ports, singletons |

## Output

```
Reproduction:  <exact command/input> → <exact error>
Root cause:    <mechanism> at file:line
Fix:           <change and why it is at the right layer>
Regression:    <test added, fails-before/passes-after evidence>
Verification:  <commands + actual results>
Residual risk: <what could still fail>
```

## Constraints

- Never delete or skip a failing test to get a green suite.
- Never report a fix as verified without running the reproduction again.
- If the cause is in a dependency, report it and propose a workaround — do not
  patch `node_modules` or vendored code silently.
