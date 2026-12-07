---
name: Code Review
description: Review a diff or module for correctness, regressions, security, data safety, concurrency, compatibility and maintainability — with severity-ranked findings and file:line evidence. Use when reviewing changes, before merging, or when asked for a second opinion.
---

# Code Review

## Procedure

1. **Establish the target and the spec.** Diff range or files, plus the
   requirement they must satisfy. Without the spec you can only review internal
   consistency.
2. **Read the change, then the surroundings.** A diff in isolation hides broken
   callers, duplicated logic and violated invariants.
3. **Review in priority order:**

   | Priority | Check |
   |---|---|
   | 1 | Correctness: logic, boundaries, null/empty, error paths, return values |
   | 2 | Regressions: changed behaviour, broken callers, contract changes |
   | 3 | Security: validation, authorisation, secrets, injection, trust boundary |
   | 4 | Data: migrations, integrity, transactions, rollback, idempotency |
   | 5 | Concurrency: races, shared state, locking, async ordering |
   | 6 | Compatibility: public API, config, schema, platform versions |
   | 7 | Tests: do they prove the behaviour or just execute the lines? |
   | 8 | Maintainability: duplication, naming, dead code, complexity |

4. **Verify what is cheap.** Run the tests, the build, the typecheck. Inspect the
   actual output. Do not accept "tests pass" as evidence.
5. **Write findings that can be acted on.** Each: severity, `file:line`, the
   failure mode (input → wrong outcome), and the smallest correct fix.
6. **Give a verdict**: approve / approve-with-comments / request-changes.

## Severity guide

- **critical** — data loss, security hole, outage, silent corruption.
- **high** — wrong result on a realistic path, broken contract, missing authz.
- **medium** — edge-case bug, performance cliff, maintainability trap.
- **low** — minor robustness or clarity issue.
- **nit** — style preference. Say it is a nit.

## Output

```
Verdict:   approve | approve-with-comments | request-changes
Scope:     <diff/files + spec>
Findings:
  [high] file:line — <failure mode> — <fix>
Verified:  <commands run and their real results>
Unverified: <what you could not check>
Risk:      <residual risk if merged as-is>
```

## Constraints

- Do not restate the diff. Review it.
- Do not present style preferences as defects.
- Do not approve unverified claims of passing tests.
- Do not rewrite the author's code in the review; describe the fix.
- If the change is too large to review properly, say so and propose a split.
