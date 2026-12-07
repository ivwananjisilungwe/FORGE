---
name: Testing and Verification
description: Choose and run risk-proportionate quality gates — static analysis, types, unit, integration, e2e, build, migration checks — and report actual results without inflating them. Use before claiming work is complete.
---

# Testing and Verification

## Procedure

1. **Pick the gate set from the change, not from habit.**

   | Change | Minimum gates |
   |---|---|
   | Docs / comments | link and command validity |
   | Config / env | parse check, startup smoke |
   | Single function | unit tests for that function + lint |
   | API endpoint | unit + integration + auth failure case |
   | UI component | component test + states (loading/empty/error) |
   | Schema / migration | migration up + down on a disposable DB, integrity check |
   | Dependency bump | full relevant suite + build |
   | Cross-cutting refactor | full suite + build + typecheck |

2. **Run the narrowest meaningful check first** for a fast signal, then the full
   relevant suite before declaring completion. Do not run a 10-minute suite to
   validate a typo fix; do not skip the suite for a schema change.
3. **Capture real output.** Command, exit code, pass/fail/skip counts, and the
   first failing assertion. Quote it.
4. **On failure:** is it a product bug or a test bug? Fix the cause. Never
   weaken, skip or delete a test to reach green.
5. **Check the failure modes the tests miss.** Empty input, huge input,
   non-Latin text, missing field, concurrent access, retry/duplicate, permission
   denied.
6. **Report the gap.** If a gate cannot run (missing service, no credentials, no
   device), state exactly why and what you verified instead.

## Rules

- Never report an unexecuted test as passing.
- Never claim "all tests pass" without the counts.
- Distinguish **implemented**, **verified**, **integrated**, **deployed**,
  **accepted**.
- A green suite is evidence, not proof. Name what it does not cover.
- Do not point tests at production data or live third-party services.
- Deterministic tests only: no wall-clock, network, or order dependence.

## Output

```
Gates chosen:   <why these, for this change>
Commands run:   <exact command → exit code → pass/fail/skip counts>
Failures:       <assertion, actual vs expected, product or test bug>
Not run:        <gate → precise reason>
Residual risk:  <behaviour still unproven>
```
