# Changelog

All notable changes to FORGE. Format: Keep a Changelog; Versioning: SemVer.

## [0.9.0-alpha.1] - 2026-12-07

Developer-experience preview: optional thin `forge` facade
(readiness, doctor delegation, inventory, advisory project
inspection, docs lookup, lifecycle dry-run plan, opt-in diagnostic
bundle), first-run onboarding docs, and the completed P08 live
benchmark adapter (real ACP dispatch via forge-runtime with
decide/reservation gates; fake transport never promoted to live).
Live journeys remain quota-blocked at qualification time; no
competitive or live-superiority claims are made.

### Added
- tools/forge facade with validated-argv delegation to the existing
  engines; offline readiness projection (no model calls, no state
  creation); bounded redacted diagnostic bundles.
- docs/developer-experience.md: quickstart, daily-coding paths,
  troubleshooting tree, opt-in migration/rollback procedure.

### Fixed
- forge-runtime ACP reader: raw-fd buffering (select+readline could
  strand complete peer messages until deadline).

### Known limitations
- Published 0.2.0 retains its approval-integrity warning until the
  S01 correction is release-qualified.
- Live qualification (S01 human TTY, Track-A pilot/full matrix,
  P09 live journeys) pending free-quota availability.

## [0.5.0-alpha.1] - 2026-12-07

FORGE benchmark engine: manifest-driven B01-B12 corpus with positive/
negative oracles, fixture runner with evidence-separated metrics,
report/compare/audit, and the frozen benchmark protocol
(docs/benchmark.md, docs/adr-benchmark.md). Legacy deterministic/
model modes over B01-B05 are preserved. Live competitive
comparison was quota-blocked at qualification time; fixture results
measure the harness only, never agent performance.

### Added
- forge-bench subcommands: doctor/list/validate/plan/run/status/
  resume/report/compare/export/audit/prune with strict manifest
  validation, atomic checkpoints, and bounded sanitized evidence.
- Corpus B06-B12 (refactor, validation, context-heavy, security,
  interruption idempotency, false-DONE integrity, integrated slice)
  with solution/defective overlays proving oracle discrimination.

### Known limitations
- Live FORGE-vs-Build comparison NOT RUN (free quota unavailable);
  no comparative superiority is claimed.

## [0.4.0-alpha.2] - 2026-12-07

FORGE interaction engine: bounded read-mostly terminal projection
over runtime checkpoints, intelligence health/graphs, and verification
evidence (docs/interact.md, docs/adr-interact.md).

### Added
- tools/forge-interact: doctor/status/inspect/summary/events/watch
  from one normalized v1 projection; incremental tail with rotation
  gaps; sanitized bounded rendering; scoped cancel/resume delegated
  to forge-runtime. No approval channel.

### Known limitations
- Direct host-agent activity has no engine events and is shown as
  host-managed/unobservable, never invented.
- Live-model journeys were quota-blocked at qualification time.

## [0.4.0-alpha.1] - 2026-12-07

FORGE verify engine: typed verification plans, operator-owned check
policy (argv allowlist, no shell), digest-bound evidence bundles with
freshness revalidation, gate evaluator with evidence-kind requirements,
and runtime task.verify binding. See docs/verify.md and docs/adr-verify.md.

### Added
- tools/forge-verify: plan/validate/run/status/report/compare/audit/
  doctor/prune; check families for existence, digest, content,
  allowlisted commands, unittest reports, negatives, archives, pack
  freshness, runtime acceptance, and exact-SHA remote CI.
- Runtime task.verify binding (required evidence gates success);
  context/intelligence integration points documented.

### Known limitations
- Verification executes repository test code only under operator
  policy templates; argv filtering is not a sandbox.
- Live-model journeys were quota-blocked at qualification time; see
  release notes when published.

## [0.3.0-alpha.1] - 2026-12-07

FORGE context engine: bounded offline repository intelligence (see
docs/context.md and docs/adr-context.md), plus the P03-S01 approval
correction carried from 0.2.1 development.

### Added
- tools/forge-context: safe discovery (Git + bounded non-Git), secret/
  binary/vendor exclusions, lexical index with provenance, explainable
  ranking, bounded context packs with byte/token budgets, per-task
  memory with provenance/confidence, explicit invalidation.
- Runtime task.context packs revalidated at dispatch (stale packs are
  declined); legacy plans unchanged.
- Measured: 1000-file cold index 0.56s, warm query 0.13s, incremental
  refresh 0.44s, pack 0.16s (medians, local machine); recall@5 1.00 on
  the seeded retrieval fixture.

### Known limitations
- Lexical/heuristic retrieval only; not semantic search or a call graph.
- Context state is local and never shipped; packs are untrusted data.
- Live agent journeys for this release were blocked by provider free
  quota exhaustion at qualification time (see release notes).

## [0.2.1-alpha.1] - 2026-12-07

Security correction (P03-S01). Approval-required runtime-managed actions
are now denied by default; the optional tty mode requires a digest-bound
interactive operator confirmation. File/CLI-based approvals from 0.2.0 are
ignored and the approve/reject subcommands are disabled. See
docs/runtime.md (Approval integrity) and SECURITY.md.

### Fixed
- Approval integrity: agents can no longer authorize their own
  permission-required operations via decision files or scripts.
- ACP prompt error responses now map to typed failure categories
  (429 transient with Retry-After, auth, provider unavailable) instead
  of being treated as success.

## [0.2.0-alpha.1] - 2026-12-07

FORGE runtime: bounded workflow coordinator (plan validation, strategy
selection, DAG scheduler, fixture + live ACP adapters, enforced
concurrency/budget/timeout policy, durable checkpoints, retries,
cancellation, structured observability). See docs/runtime.md.

### Added
- tools/forge-runtime: typed plan schema, direct/sequential/concurrent
  strategy policy with decision traces, dependency scheduler with
  validated transitions, hard concurrency cap 2, resource-aware
  admission, zero-spend guard, atomic checkpoints with resume,
  typed retry/backoff/cooldown, per-attempt timeouts, native
  permission forwarding (allow-once/reject-once), bounded events.
- docs/runtime.md, docs/adr-runtime.md, examples/ workflow plans.
- tests/test_p03.py (S01-S12); live ACP test opt-in via FORGE_LIVE_ACP=1.

### Known limitations
- Enforcement scope is runtime-managed tasks only; not a sandbox and
  no interception of arbitrary OpenCode tool calls.
- Live cancellation is best-effort (ACP cancel + owned process cleanup).

## [0.1.0-alpha.1] - 2026-12-07

First public alpha of the portable core.

### Added
- Sanitized primary agent with the adaptive execution contract
  (direct / concurrent / dynamic workflow), provider-independent.
- 15 specialist agents + 2 generic workers, least-privilege permissions,
  recursion denied, no model pins.
- 12 original FORGE skills.
- forge-install: install / update / uninstall / rollback / status with
  backups, conflict detection, dry-run, global and project modes.
- forge-validate, forge-doctor, forge-stage, forge-bench (B01-B05).
- Deterministic offline test suite and GitHub Actions CI.

### Changed
- forge-state: single-process bounded listing, --limit/--json, schema
  versioning, atomic locked writes, corruption recovery.
- forge-authz: advisory labelling, bypass-pattern coverage, atomic writes.
- forge-skills: portable state resolution, selection recording fixed.

### Known limitations
- Permission rules are pattern-based, not a sandbox.
- Live permission prompt behaviour requires an interactive session.
- Model-driven benchmark mode is not run by CI.
