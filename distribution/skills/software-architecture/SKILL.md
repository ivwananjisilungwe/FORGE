---
name: Software Architecture
description: Make and document structural decisions — boundaries, interfaces, data ownership, failure semantics, trade-offs and migration paths. Use when designing a system or component, choosing between approaches, or recording an ADR.
---

# Software Architecture

## Procedure

1. **Constraints before designs.** Scale, team size, deadlines, deployment
   target, existing contracts, regulatory or platform limits, budget. Write them
   down; a design without constraints is decoration.
2. **Name the decision.** One decision per pass. Split bundled questions
   ("which database and which queue and which auth") into separate decisions.
3. **Options.** Two or three real alternatives, including "do nothing" or "keep
   the current design". For each: shape, cost, risk, reversibility, operational
   burden, migration effort, team familiarity.
4. **Decide.** Choose one and state the conditions under which you would flip.
5. **Boundaries.** Modules and their single responsibility, ownership of data,
   allowed dependency direction, public interfaces, what is internal.
6. **Contracts.** API shapes, error semantics, idempotency, versioning, event
   schemas, compatibility rules.
7. **Failure semantics.** What happens on partial failure, timeout, retry,
   duplicate delivery, unavailable dependency. Prefer explicit degradation over
   silent corruption.
8. **Migration.** Ordered, independently shippable steps with checkpoints and a
   rollback at each. No big-bang cutover unless the user accepts the risk.
9. **Record.** ADR with status, context, decision, consequences, rejected
   alternatives.

## Heuristics

- Prefer the simplest design that meets the constraints; complexity must be
  justified by a named requirement.
- Push complexity to the edges: keep the core domain free of framework detail.
- Make the boundary explicit before the implementation: types, schemas, errors.
- One reason to change per module. If two teams change one file weekly, the
  boundary is wrong.
- Optimise for reversibility where uncertainty is high.
- Do not introduce a distributed system to solve a single-process problem.

## Output

```
Context & constraints:  <observed, with references>
Decision:               <one sentence>
Options:                <table: option / pros / cons / cost / reversibility>
Target design:          <components, responsibilities, interfaces, data flow>
Failure semantics:      <what breaks and how it degrades>
Migration:              <ordered steps, checkpoints, rollback>
Risks & experiments:    <cheapest test that de-risks each>
Open questions:         <decisions the user must make>
```

## Constraints

- Separate observed facts from assumptions.
- Never claim a design is implemented; it is a proposal until verified.
- Flag anything requiring downtime, destructive migration or data loss.
- Do not design for hypothetical scale that is not in the constraints.
