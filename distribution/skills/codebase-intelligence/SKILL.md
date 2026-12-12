---
name: Codebase Intelligence
description: Use the deterministic FORGE architecture map (forge-arch/Floorplan) before planning, implementing, debugging or verifying in an unfamiliar or multi-repo codebase — relevant modules, endpoints, dependencies, tests and risks with source references. Use when starting work in a new repo, changing shared APIs/auth/data, tracing a feature across frontend and backend, estimating change impact, or checking architecture health/freshness. The map is a verified lead, never a substitute for reading the source files you will change.
---

# Codebase Intelligence

FORGE carries a deterministic architecture map per project, built by the
vendored Floorplan runtime through `forge-arch`. Extraction (files,
imports, symbols, endpoints, request→endpoint matches, health) is local
Node code with **zero model tokens**; only optional name/description
enrichment ever involves a model, in-session and opt-in.

## Resolve the tool

- Installed: `<opencode-config>/forge/bin/forge-arch`
- Checkout: `tools/forge-arch`
- Verify once per session: `forge-arch doctor` (node ≥18, vendor integrity).

## Operating modes (`.forge-arch.json` → `mode`)

- `disabled` — no scans/watchers; status/doctor/cache only.
- `manual` — explicit subcommands only.
- `smart` (default) — refresh at engineering checkpoints (below); no daemon.
- `live` — only when explicitly enabled: `forge-arch watch` foreground
  watcher (debounced, single-flight). Never start it silently.

## Checkpoint procedure (smart mode)

1. **Session/task start**: `forge-arch status`. If no map, run `map`.
   If stale, run `refresh` before planning.
2. **Before planning**: `forge-arch query "<task terms>"` — bounded pack
   with source refs (files, routes, verified neighbours, tests, risks).
   Raise `--depth`/`--budget-bytes` only when the pack says truncated.
3. **Before changing shared surfaces** (API routes, auth, schemas,
   shared libs): `forge-arch impact` (worktree vs HEAD, `--against
   <ref|branch:name>`, or `--files a,b`). Treat `verified` links as
   evidence and `inferred` same-module neighbours as leads only.
4. **Feature questions** ("trace checkout"): `forge-arch trace <words>`.
   Quote its missing-links section; do not invent unlisted hops.
5. **Implementation completion / pre-commit / release prep**: `refresh`.
   Handle NEXT codes: `assign_new_files` (deterministic arch regenerates
   only if FORGE-owned; otherwise edit `floorplan/architecture.json`
   yourself), `fix_build` (fix architecture.json per build errors),
   `describe`/`recent_work` (optional, in-session only).
6. **Verification/security checkpoints**: `forge-arch health` — redacted
   findings only; never paste secret values anywhere.

## Hard rules

- The map is **not truth**: verify every consequential claim in the
  original source file (the pack gives file:line refs for this).
- Never overwrite a user/AI-edited `floorplan/architecture.json` or
  `descriptions/*.json`; deterministic regeneration only touches files
  whose hash FORGE itself recorded.
- Never commit `floorplan/` (it self-ignores) or FORGE arch state;
  `.forge-arch.json` config is safe and secret-free.
- Dashboard (`forge-arch dashboard`) binds 127.0.0.1 only. Its Ask bar
  is user-initiated; automation never calls it.
- If Floorplan/node is unavailable, continue with repository-discovery
  + forge-context; report the degradation (`doctor` output), don't stall.

## Optional AI enrichment (explicit opt-in)

Set `"aiEnrichment": true` in `.forge-arch.json`, run
`forge-arch describe`, fill each worksheet's `descriptions/*.json` in
the current session from the worksheet digests, then `forge-arch build`.
Unchanged entries carry over on refresh via upstream fingerprints, so
enrichment is paid once per changed signature, not per refresh.
