# Changelog

All notable changes to FORGE. Format: Keep a Changelog; Versioning: SemVer.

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
