# Skills Provenance and Routing Review (Phase 01)

Method: inspected frontmatter/content of all 14 private skills; scanned
for secrets and machine-specific paths (zero hits in the 12 included);
checked for vendor coupling (MCP servers, vendor CLIs, brand workflows).

## Included in distribution/skills/ (13, MIT, original FORGE)

api-contracts, code-review, debugging, deployment-safety, documentation,
git-workflow, repository-discovery, security-review,
session-progress-tracking, software-architecture, task-planning,
testing-and-verification, codebase-intelligence (CI01, 2026-12-12).

Basis: uniform original FORGE skill format, generic content, no vendor
dependencies, no private references. Verified behaviour: forge-skills
discovers all 13 from distribution/skills; select records
skills_selected and used records skills_used in checkpoint state
(tests/test_p01.py encodes this end-to-end). codebase-intelligence
refers only to FORGE's own forge-arch tool (which wraps the separately
vendored, MIT-licensed Floorplan runtime; see
docs/third-party-notices.md) and to no vendor CLI/account.

## Excluded (2)

aidesigner-frontend - vendor workflow for a specific hosted design MCP/CLI;
redistribution rights unestablished. use-railway - vendor platform skill
with its own references/scripts; rights unestablished. Neither is copied;
reimplement original equivalents only if a future phase needs them.

## Routing fixes made in Phase 01

forge-skills previously called a hardcoded private forge-state path with
an unsupported --key argument, so selection recording silently failed.
It now resolves a sibling/PATH forge-state (FORGE_STATE_BIN override)
and records via forge-state --set (new in forge-state). Discovery remains
on-demand only; no routine task requires a discovery ritual.
