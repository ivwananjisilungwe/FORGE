# FORGE

Adaptive, resource-efficient, evidence-driven AI software engineering agent
built on OpenCode.

Publisher: Ivwananji Technologies
Repository: github.com/ivwananjisilungwe/FORGE
Status: 0.10.0-beta.1 codebase-intelligence preview (development branch;
not yet release-qualified). Published releases: v0.1.0-alpha.1,
v0.2.0-alpha.1. See CHANGELOG.md.

## What FORGE is

- Natural-language engineering objectives; no slash commands, manual agent
  selection, or execution-mode selection required from the user.
- Direct implementation by default; specialist delegation only when it pays.
- Adaptive execution contract (direct / concurrent / dynamic workflow)
  implemented in the primary agent prompt.
- Least-privilege permission profiles (never wildcard allow), honest
  advisory vs enforced labelling, provider-independent configuration.
- Lightweight tools (Python stdlib + pinned vendored Floorplan runtime);
  no daemon, no database. The architecture dashboard is opt-in and
  localhost-only (`forge-arch dashboard`).

The runtime (typed workflows), context, intelligence (routing, quota
circuit breaker, budgets), verify (plans, evidence, gates), interaction
(projection, watch) and benchmark engines are implemented on development
branches with their own offline qualification evidence; see the phase
registers and docs/compatibility-matrix.md, docs/permissions.md and
docs/adr-developer-experience.md for exactly what is verified today.
Live (model-dispatched) qualification evidence is quota-gated: no live
coding, benchmark or adversarial claim is made until real dispatch
evidence exists.

## Repository layout

- distribution/ - sanitized distributable candidate: primary agent
  (agents/forge.md), specialist agents, skills, and a provider-independent
  opencode.json.example template.
- tools/ - stdlib-only Python tools: forge (thin developer facade),
  forge-install/forge-stage/forge-package (install, staging, packaging),
  forge-doctor (environment detection), forge-validate (distribution
  validator), forge-runtime (typed workflows), forge-context,
  forge-intelligence (routes/quota/budgets), forge-verify (plans/evidence/
  gates), forge-interact (projection/watch), forge-bench (B01-B12 corpus
  with live-adapter transport contract), forge-state/forge-authz/
  forge-skills (checkpoints, advisory authz, skill router),
  forge-policy (security profiles, fail-closed dispatch enforcement),
  forge-secretscan (deterministic local secret scan), forge-arch
  (dynamic codebase intelligence over the vendored Floorplan runtime
  in tools/floorplan-vendor/, pinned MIT).
- tests/ - automated tests (python3 -m unittest discover -s tests) and
  benchmark fixtures B01-B12 with deterministic checks and a fake ACP peer
  for transport-contract tests.
- docs/ - ADRs, per-engine references, compatibility matrix, permissions
  model, skills provenance, developer experience and troubleshooting.

## Install

  # global (into your OpenCode config directory)
  tools/forge-install install --dry-run
  tools/forge-install install

  # or project-local (./.opencode)
  tools/forge-install install --mode project

  tools/forge-install status
  tools/forge-install update      # refuses files you edited unless --force
  tools/forge-install rollback
  tools/forge-install uninstall

Bounded repository context (offline indexing, budgeted packs, task memory):

  forge-context refresh --root .
  forge-context query "Store total" --root .
  forge-context pack --root . --task t1 --objective "..." --q "..."
  forge-context doctor --root .
  forge-verify run --plan verify-plan.json --root .  # evidence-bound checks
  forge-verify status --plan PLAN_ID --root .
  forge-interact status --root .        # read-only projection (--json too)
  forge-interact watch --root . --workflow ID
  forge readiness                       # offline first-run check (optional facade)
  forge doctor --json                   # environment detection via forge-doctor
  forge-bench validate --root .          # offline benchmark corpus (explicit only)
  forge-bench run --tasks B01 --adapter solution --root .

See docs/context.md. Context text is untrusted data, never authorization.

Dynamic codebase intelligence (deterministic architecture map, zero
model tokens in the tool; see docs/codebase-intelligence.md):

  forge-arch map --root .                # full deterministic map
  forge-arch refresh --root .            # incremental (fingerprints)
  forge-arch query "payment flow" --root .
  forge-arch impact --root .             # worktree vs HEAD consequences
  forge-arch trace "checkout" --root .   # feature trace with gaps listed
  forge-arch health --root .             # redacted security health
  forge-arch dashboard --root .          # local map UI (127.0.0.1 only)
  forge-arch status|doctor|bench --root .

In chat: /forge-map, /forge-refresh, /forge-impact, /forge-trace,
/forge-health, /forge-architecture, /forge-intelligence, /forge-diff,
/forge-cache, /forge-doctor. Modes (disabled/manual/smart/live) live in
.forge-arch.json; Live watch is explicit-only (`forge-arch watch`).

Development status: the published releases (0.1.0-alpha.1,
0.2.0-alpha.1) contain only the portable core. **v0.2.0-alpha.1 carries a
known approval-integrity weakness** (writable decision files): operate it
default-denied. The runtime/context/intelligence/verify/interaction/
benchmark/DX engines, the approval-integrity correction (S01), and this
developer-experience preview live on development branches and are not in
any published release; do not expect branch capabilities from a published
archive. Release candidates for v0.2.1/v0.3.0/v0.4.0/v0.5.0/v0.9.0 are
withheld until their qualification gates close. See
docs/developer-experience.md for the quickstart and honest scope.

The installer never modifies your opencode.json, credentials, or unrelated
files; every overwrite is backed up under .forge/backups/ first. After
installation, add your own provider/model configuration as usual and select
the `forge` agent. Inference cost and availability depend on your provider.

## Quick check (offline, no live config touched)

  tools/forge-validate distribution
  tools/forge-doctor
  tools/forge-stage --dry-run --dest /tmp/forge-preview
  python3 -m unittest discover -s tests

## Managed execution profiles (security)

FORGE defines three execution profiles (tools/forge-policy):

- offline-readonly: no model dispatch, no untrusted-code execution.
- trusted-local: everyday coding on your own project; NOT isolated -
  native OpenCode permissions and your operator policy are the
  boundary.
- restricted: the worker runs inside a verified bubblewrap boundary
  (read-only base, private read-only HOME, no network, cleared
  environment, workspace-only writes). If the boundary is unavailable the
  profile is refused; FORGE never silently downgrades to bare execution.

Profiles are validated at dispatch (forge-runtime, forge-bench), pinned
into the plan digest, and revalidated on resume. Plans are untrusted and
can only request tighter controls than the operator policy. `forge-policy
status` reports which facilities actually work on the host.

## Independence and sanitization

FORGE is an independent OpenCode-based engineering agent developed by
Ivwananji Technologies. This repository contains only reviewed,
distributable components: least-privilege permissions, no credentials, no
personal paths, and no provider or model pins.

## License

MIT for original FORGE components (see LICENSE). Vendor-owned skills are
excluded pending redistribution rights; see docs/skills-provenance.md.
