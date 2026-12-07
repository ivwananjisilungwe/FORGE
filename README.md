# FORGE

Adaptive, resource-efficient, evidence-driven AI software engineering agent
built on OpenCode.

Publisher: Ivwananji Technologies
Proposed remote: github.com/ivwananjisilungwe/forge (not yet created)
Status: 0.1.0-alpha.1 portable core (Phase 02). See CHANGELOG.md.

## What FORGE is

- Natural-language engineering objectives; no slash commands, manual agent
  selection, or execution-mode selection required from the user.
- Direct implementation by default; specialist delegation only when it pays.
- Adaptive execution contract (direct / concurrent / dynamic workflow)
  implemented in the primary agent prompt.
- Least-privilege permission profiles (never wildcard allow), honest
  advisory vs enforced labelling, provider-independent configuration.
- Lightweight stdlib-only tools; no daemon, no database, no dashboard.

Long-term items (runtime-enforced workflow orchestration, dynamic model
routing, budget enforcement, project-memory engine) remain future roadmap
items and are labelled as such wherever they appear. See
docs/compatibility-matrix.md and docs/permissions.md for what is verified
today.

## Repository layout

- distribution/ - sanitized distributable candidate: primary agent
  (agents/forge.md), 15 specialists + 2 workers, 12 skills, and a
  provider-independent opencode.json.example template.
- tools/ - forge-state (checkpoints), forge-authz (advisory classifier),
  forge-skills (skill router), forge-validate (distribution validator),
  forge-doctor (environment detection), forge-stage (isolated staging /
  dry-run), forge-bench (B01-B05 benchmark harness). Python/bash stdlib.
- tests/ - automated tests (python3 -m unittest discover -s tests) and
  benchmark fixtures B01-B05 with deterministic checks.
- docs/ - capability audit, component inventory, compatibility matrix,
  permissions model, skills provenance, benchmarks, phase reports.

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

Development status: the published release is 0.2.0-alpha.1, which carries
a known approval-integrity weakness - operate it default-denied. The
runtime/context/intelligence/verify/interaction/benchmark/DX engines
live on development branches and are not in 0.2.0. See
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

## Independence and sanitization

FORGE is an independent OpenCode-based engineering agent developed by
Ivwananji Technologies. This repository contains only reviewed,
distributable components: least-privilege permissions, no credentials, no
personal paths, and no provider or model pins.

## License

MIT for original FORGE components (see LICENSE). Vendor-owned skills are
excluded pending redistribution rights; see docs/skills-provenance.md.
