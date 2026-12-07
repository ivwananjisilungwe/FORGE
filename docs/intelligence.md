# FORGE intelligence engine

Provider-independent routing policy for runtime-managed tasks:
deterministic selection among operator-authorized routes, persistent
quota health with circuit breaking, budget reservations, evidence
profiles, and continuity graphs. It never spends money, never
approves operations, and never switches your primary model.

## Commands

    forge-intelligence doctor [--json]
    forge-intelligence catalog validate|list --catalog catalog.json
    forge-intelligence decide --profile profile.json [--catalog F] [--json]
    forge-intelligence observe --route R --category transient_429 --retry-after-s 60 ...
    forge-intelligence lease --pool P --id REQUEST_ID
    forge-intelligence reserve --task T --route R [--est-cost-usd X]
    forge-intelligence settle --reservation ID [--cost-usd X]
    forge-intelligence budget [--json]
    forge-intelligence evidence stats|purge [--json]
    forge-intelligence graph init|validate|status|set-state --id G ...

Catalog resolution: --catalog FILE, else $XDG_CONFIG_HOME/forge-intelligence/catalog.json,
else the built-in zero-cost allowlist (two OpenCode free routes in the
shared opencode-free pool, provenance builtin). Billing is never
inferred from a model name: every route carries an evidence string
and an optional expiry; unknown billing is ineligible at zero cap.

## Decisions

`decide` returns ranked eligible routes with scores/reasons, excluded
routes with gate reasons, confidence from live sample counts (fixture
observations never affect live ranking), and an explicit no-route
result when nothing is eligible. Operator preference
(profile.preferred_route) is a soft priority among eligible routes.

## Quota health and circuit breaking

Observations update per-pool health: quota_exhausted opens the pool
circuit until the provider-stated Retry-After (clamped to 24h; absent
value defaults to 1h); transient failures get bounded cooldown with
backoff; auth failures mark the route auth_required and never retry.
After expiry the pool is half-open: a single lease-guarded probe
dispatch may proceed; failure reopens, success closes. State persists
across restarts; corrupt state fails closed (exit 3), never resets to
unlimited. Override the clock for tests with FORGE_INTEL_NOW (epoch).

## Budgets

Operator ceiling (budgets.json ceilings.max_cost_usd_total, default 0)
is enforced at reservation time. Free-class routes reserve 0. Unknown
cost on non-free routes is declined. Settlements record actual cost
when the provider reports it; otherwise the route is flagged
unknown-cost - unknown is never treated as zero spend available.

## Continuity graphs

Versioned DAGs of work items (implementation, offline/live
verification, security, publication) with validated transitions.
External blocks propagate only to dependents; security/publication
dependencies stay hard. `graph status` reports ready set, blockers,
earliest retry, and whether a real operator action is required.

## Limits

- Scope is runtime-managed tasks only; no global host control.
- Same-user local processes can tamper with state files; validate
  and fail closed, do not treat files as authentication.
- Token/cost figures are provider-reported or null; context token
  estimates are heuristics (bytes/4), never billing truth.

