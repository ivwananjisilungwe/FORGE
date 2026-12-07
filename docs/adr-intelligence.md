# ADR 0003: FORGE intelligence routing (P05)

Status: accepted for 0.3.0-alpha.2 (pending live qualification).

Decision: a stdlib-only local control plane, tools/forge-intelligence,
plus additive optional plan fields in forge-runtime (task.route,
task.work_class, limits.intelligence.enabled). No proxy, daemon,
account management, or provider-side effects.

- Policy vs observations: the route catalog is operator-owned config
  (authorization + billing evidence + expiry). Mutable health, budgets,
  and evidence live in separate state files. Models and workers can
  propose (task profile) but never widen policy, spend, or approvals.
- Selection: hard eligibility gates first (authorization, billing
  class vs profile cap, capabilities, context capacity, pool health),
  then deterministic scoring from LIVE acceptance outcomes only
  (fixture observations never train live ranking), stable tie-breaks.
- Quota model: pools are explicit in the catalog. Quota exhaustion
  opens the pool circuit for all its routes; aliases in unknown pools
  are never assumed independent. Half-open probing is lease-guarded
  and only at/after the provider-stated eligibility time.
- Budgets: reservations are atomic per task/route with settle/release
  reconciliation; unknown cost is declined at zero ceiling and stays
  null thereafter - never treated as spare budget.
- Continuity: versioned work graphs with validated transitions live in
  intelligence state; publication nodes can only become ready when
  dependencies complete. The tool reports eligibility; it never
  publishes or approves anything by itself.

Alternatives rejected: proxy gateway (new attack surface, credential
custody), learned bandit/ML routing (tiny samples, unexplainable),
prompt-only self-routing (the P03 J03 failure mode).

Trust boundary: same-user local processes are not isolated from each
other. Intelligence state files are integrity-checked shapes, not
authenticated channels; a hostile local process with filesystem write
access to state can forge observations. Mitigation is procedural
(operator-owned state dir, 0600 files) plus fail-closed validation.

