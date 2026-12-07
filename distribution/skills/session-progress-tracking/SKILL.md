---
name: Session Progress Tracking
description: Keep a live, accurate TODO and a recoverable session checkpoint — create tasks, update statuses with evidence, reconcile subagent reports, and restore state after interruption or compaction. Use at the start of multi-step work and before any long pause or handoff.
---

# Session Progress Tracking

## Live TODO (primary record)

Use `todowrite`. Supported statuses only: `pending`, `in_progress`,
`completed`, `cancelled`.

**Create** when the task has 3+ actionable steps:

```
1. [in_progress] orient: read AGENTS.md, locate target files
2. [pending]     implement <specific change>
3. [pending]     verify: <exact command>
4. [pending]     report: evidence + limits
```

**Update on every boundary** — start, completion, block, delegation, child
return, gate pass/fail, scope change. At most one `in_progress`.

**Completion requires evidence**: a test run, a build, a diff, a read-back.
"Code written" is not complete.

**Reconcile children**: when a subagent reports, update only its own item.
Put `[T3 → forge-backend]` in the task text to keep ownership visible. A child
reporting partial/blocked work does not complete the task.

**Close out**: every item `completed` or `cancelled` with a reason, then a final
`todowrite`.

## Checkpoint (recovery record)

Native TODO is primary; the checkpoint survives compaction and session resume.
Use the helper — do not hand-write JSON:

```bash
F=~/.config/opencode/forge/bin/forge-state
$F set --objective "Add token refresh to auth API" \
        --task "T1=completed" --task "T2=in_progress" --task "T3=pending" \
        --child "T3=ses_abc123" \
        --done "T1: mapped auth middleware at src/auth.ts:40" \
        --verify "T1: npm test auth → 12 passed" \
        --next "implement refresh endpoint" \
        --blocker "none"

$F get          # restore this session's checkpoint
$F list         # list sessions with checkpoints
```

State lives at `~/.local/state/opencode/forge/sessions/<session-id>.json`,
keyed by `OPENCODE_SESSION_ID`.

**Write a checkpoint** before: a long subagent run, a risky operation, a context
compaction risk, a handoff, or the end of a turn with unfinished work.

**Contents**: session id, objective, tasks + states, dependencies, child session
references, completed work, verification outcomes, blockers, next steps.
**Never** store secrets or transcript dumps.

## Resume procedure

1. `forge-state get` for this session.
2. Compare against the native TODO — the TODO wins if they disagree, and the
   checkpoint explains why the gap exists.
3. Re-verify anything the checkpoint claims was completed but that has no
   evidence attached.
4. Rebuild the TODO with outstanding items only, first item `in_progress`.
5. Continue from the next legitimate step. Do not redo completed work; do not
   pretend an unfinished task succeeded.

## Constraints

- Never mix sessions or copy another session's tasks.
- Never mark a task complete to make the list look better.
- Never let the TODO go stale — update it in the same turn as the work.
