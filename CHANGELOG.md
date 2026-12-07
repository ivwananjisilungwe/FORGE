# Changelog

All notable changes to FORGE. Format: Keep a Changelog; Versioning: SemVer.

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
