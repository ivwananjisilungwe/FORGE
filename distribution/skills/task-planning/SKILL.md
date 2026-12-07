---
name: Task Planning
description: Turn a request into an executable plan with a live TODO — classify the intent, choose the execution tier, define tasks with owners and acceptance criteria, and identify what can run in parallel. Use before starting any multi-step task.
---

# Task Planning

## Procedure

1. **Classify.** State the intent in one sentence and the deliverable in one
   sentence. If they disagree, ask or state your assumption.
2. **Pick the tier.**
   - T0 direct answer · T1 single step · T2 multi-step · T3 complex/parallel ·
     T4 high-risk/approval-gated.
   Do not inflate. A one-file fix is not T3.
3. **List what you know vs what you must find out.** Discovery tasks come before
   implementation tasks.
4. **Decompose.** Each task must be independently verifiable and small enough to
   finish in one pass. Aim for 3–7 tasks at T2, more only at T3.
5. **Assign.** Mark each task: `self`, or a specialist ID (`forge-backend`, …).
   Only assign to a specialist when the specialisation measurably helps.
6. **Order and parallelise.** Identify dependencies. Tasks with no shared files
   and no ordering constraint can run concurrently (cap: 3 writers).
7. **Define done per task.** Acceptance criterion + verification command. "Code
   written" is not done.
8. **Write the TODO** with `todowrite`: statuses `pending` / `in_progress` /
   `completed` / `cancelled`, exactly one `in_progress`.
9. **Re-plan on evidence.** If discovery invalidates the plan, rewrite the TODO
   immediately rather than forcing the original steps.

## Plan shape

```
Objective:      <one sentence, outcome-shaped>
Tier:           T0–T4 and why
Assumptions:    <what you are proceeding on>
Risks:          <what could break, and the rollback>
Tasks:
  T1 [self]                 <action>            done when <criterion>
  T2 [forge-backend]        <action>            done when <criterion>
  T3 [forge-qa, after T2]   <action>            done when <criterion>
Parallel:       T2 and T4 (no shared files)
Approvals:      <gates that need the user>
```

## Constraints

- Never create TODO items you will not act on.
- Never mark a task complete because code exists — require evidence.
- Keep one `in_progress` item; queue the rest.
- If a task is blocked, keep it `pending`/`in_progress` with the blocker named and
  add the unblocking task.
- Do not delegate work you can finish faster than you can brief it.
