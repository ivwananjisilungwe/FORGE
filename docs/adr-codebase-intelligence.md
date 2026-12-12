# ADR — Dynamic codebase intelligence (FORGE × Floorplan)

Status: accepted (2026-12-12, branch `feature/forge-dynamic-codebase-intelligence-01`)
Upstream: Floorplan 0.11.0 @ `94f81b463b7617e06d873ac71323ce71644c8399` (MIT)

## Context

FORGE had bounded lexical context (`forge-context`) and a skills-level
repository-discovery procedure, but no structural model: no verified
import/HTTP graph, no endpoint→screen matching, no incremental
architecture state, and no architecture health view. Floorplan provides
exactly those mechanics as zero-dependency Node scripts, but ships as a
Claude Code / Codex plugin — not consumable by OpenCode — and its
*naming/describing* steps require a model. FORGE needs the mechanics
deterministically and offline, without assuming Claude/Codex CLIs, and
without spending tokens on routine refreshes.

## Decision

1. **Vendored, pinned runtime.** `tools/floorplan-vendor/{scripts,assets}`
   is a byte-exact subset of upstream `skills/floorplan/` at the pinned
   commit (47 files, verified against upstream `CHECKSUMS.txt`:
   48/48 matched incl. LICENSE). `FORGE-PROVENANCE.json` records per-file
   SHA-256 and the upgrade procedure. The `scripts/../assets` relative
   layout upstream requires is preserved. No runtime downloads ever.
2. **Subprocess adapter, one seam.** `tools/forge-arch` is the only
   FORGE component that knows Floorplan exists. It invokes
   `scan/build/refresh/describe/status/recent` with `--json --unattended`
   and `FLOORPLAN_AGENT=none`, so upstream writes only `<root>/floorplan/`
   and never assumes a Claude/Codex CLI. Replacing/upgrading Floorplan
   touches only the vendor tree + this adapter.
3. **Deterministic by default; AI is an explicit, in-session step.**
   FORGE generates `architecture.json` deterministically from `scan.json`
   (repo/kind heuristics, directory nodes, external-package nodes).
   Build/tests/health/query/impact/trace then run with **zero model
   inference**. Optional enrichment (`forge-arch describe` → the running
   FORGE session fills worksheets → `forge-arch build`) reuses the
   already-paid session context; the tool never launches a model, and
   disabled-by-default `aiEnrichment` gates even that suggestion path in
   smart/live configs. Unchanged descriptions are carried over by
   upstream `refresh.mjs` fingerprints/signature logic.
4. **Versioned internal schema.** `forge/architecture@1` (state dir,
   below) normalizes `graph.json` + `scan.json`: nodes, files (with
   content/signature hashes and symbols+lines), routes (file+line),
   links tagged `verified` (scan-extracted import/HTTP) vs `asserted`
   (explicit architecture edges) vs `inferred` (FORGE heuristics),
   health findings (secret values never copied), repo identities
   (branch+HEAD), freshness. The map is a lead, not truth: query output
   always carries source references and FORGE verifies files before
   consequential edits (skill + command text).
5. **Operating modes, honestly mapped to what OpenCode actually offers.**
   FORGE's verified surface is agents/skills/commands + CLI tools; no
   tool-execution lifecycle hook is verified (compatibility matrix), so
   no plugin hook is invented.
   - `disabled`: tool refuses scan/watch (status/doctor/cache still work).
   - `manual`: explicit subcommands only.
   - `smart` (default): the codebase-intelligence skill + `/forge-*`
     commands drive checkpoint refreshes (session/task start when stale,
     implementation completion, pre-commit/pre-release) through the same
     CLI — automatic *within* FORGE's real execution model, no daemon.
   - `live`: explicit `forge-arch watch` foreground watcher (debounced,
     single-flight, excludes `floorplan/` itself). Never auto-started.
6. **State placement.** Floorplan artifacts live in `<root>/floorplan/`
   (upstream convention, self-gitignoring). FORGE state (config
   resolution cache, `current.json`, snapshots, watch manifest, lock)
   lives in `$XDG_STATE_HOME/forge-arch/<project-id>/` — the
   `forge-context` pattern. Project config is `<root>/.forge-arch.json`
   (visible, committable, secret-free). Nothing sensitive is committed:
   health findings store pattern names + locations only.
7. **Budgets** (modest-hardware defaults, all configurable): scan via
   upstream `--max-file-kb`, FORGE-side file/byte caps for query packs
   (default 8k tokens ≈ 32KB rendered, hard 64KB), snapshot retention 10,
   watch debounce 2s + poll 5s, single-flight refresh lock with timeout,
   worker concurrency left at upstream's sequential scripts (node CPU is
   the bound; no parallelism claimed).

## Rejected alternatives

- *Claude/Codex plugin install*: not an OpenCode mechanism; silently
  assumes foreign CLIs and accounts. Rejected.
- *npm dependency*: upstream has no publishable library API; scripts
  are the product. Vendoring pins supply chain and works offline.
- *Reimplementing extraction in Python*: duplicates ~700KB of tested
  parsers (25+ frameworks) and drifts. Rejected; FORGE adds only what
  upstream lacks (impact/query/config/watch/budgets).
- *Daemon MCP server*: contradicts FORGE's no-daemon posture and the
  unverified plugin surface. Rejected.

## Consequences / risks

- Dashboard: upstream `serve.mjs` binds `127.0.0.1` only and rejects
  foreign `Host` headers (verified). Its Ask bar, if a human types in
  the browser, may invoke a locally installed claude/codex CLI — that is
  user-initiated, never triggered by FORGE automation, and documented.
- Refresh rename detection is fingerprint-based; a rename *plus* class
  rename reads as delete+new (verified in qualification). Descriptions
  then need `describe` — reported, not hidden.
- Dart/Flutter: upstream has no Dart extractor; FORGE still maps the
  repo structure deterministically and labels Dart edges unverified.
- Vendor upgrades are manual by design (pin → checksum → tests → bench).

## Evidence

`docs/codebase-intelligence.md` (operator reference),
`tests/test_ci01.py` (qualification), `forge-arch bench` output in the
mission report. Compatibility matrix updated with verified rows only.
