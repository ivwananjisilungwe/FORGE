# Dynamic codebase intelligence (`forge-arch`)

FORGE can now maintain a deterministic, local architecture map of a
project — files, modules, routes, request→endpoint links, external
dependencies, screens and health findings — and consult it while
planning, implementing, debugging and verifying. The mechanical work is
done by the vendored **Floorplan** runtime (MIT, pinned v0.11.0); FORGE
adds discovery, incremental coordination, contextual retrieval, impact
analysis, feature tracing, operating modes, budgets and native commands.

```mermaid
flowchart LR
    subgraph project["Your project"]
        code["source code (one repo, monorepo, or several repos side by side)"]
        fp["floorplan/ (upstream artifacts, self-gitignoring)"]
    end
    code -->|"forge-arch map/refresh"| scan["Floorplan scan.mjs<br/>files, imports, symbols, routes, requests"]
    scan -->|"deterministic architecture.json"| build["Floorplan build.mjs<br/>graph.json + index.html + health"]
    build --> fp
    scan --> cur["forge/architecture@1<br/>FORGE state (XDG, not committed)"]
    cur --> q["query / impact / trace<br/>(bounded packs, source refs)"]
    q --> agent["FORGE session (verifies in source)"]
    agent -->|"describe (opt-in) + build"| build
    fp --> dash["dashboard: serve.mjs on 127.0.0.1"]
```

## Token & privacy behaviour (what costs what)

| Operation | Model inference | Network |
|---|---|---|
| map / refresh / build / status / query / impact / trace / diff / cache / doctor / bench / watch | **none (0 tokens)** | none |
| dashboard rendering | none | localhost only |
| `describe` staging + filling worksheets | only if you opt in (`aiEnrichment: true`) and only via your already-running FORGE session | none added by FORGE |
| Dashboard **Ask bar** (browser UI) | user-initiated only; may call a locally installed claude/codex CLI | your existing account, as upstream documents |

`forge-arch` never launches a model, never uploads source, and its
health/query outputs never contain secret values (pattern kind + file +
line only).

## Install

Already installed with FORGE (`tools/forge-install install` ships
`forge/bin/forge-arch`, the pinned vendor tree under `forge/floorplan-vendor/`,
the `/forge-*` commands and the `codebase-intelligence` skill).
Requirements: Python ≥3.9, Node ≥18, git (optional). No downloads at
runtime; the vendor tree is byte-exact and checksum-verified
(`forge-arch doctor` / `vendor-check`).

Upgrading Floorplan later: replace `tools/floorplan-vendor/{scripts,assets}`
from the new pinned commit, update `LICENSE`/`CHECKSUMS.txt`, regenerate
`FORGE-PROVENANCE.json`, re-run `tests/test_ci01.py` and `doctor`.

## Quick start

```bash
forge-arch doctor                 # node, vendor integrity, config
forge-arch map                    # deterministic first map (zero tokens)
forge-arch status                 # mode, freshness, discovery, counts
forge-arch query "payment checkout" --root .
forge-arch impact                 # worktree vs HEAD consequences
forge-arch trace "refund flow"    # endpoint <-> callers/tests, gaps listed
forge-arch health                 # redacted health findings
forge-arch dashboard              # http://127.0.0.1:<port> (Ctrl-C stops)
forge-arch bench                  # measured cold/warm/incremental timings
```

In OpenCode chat: `/forge-map`, `/forge-refresh`, `/forge-architecture`,
`/forge-intelligence`, `/forge-health`, `/forge-impact`, `/forge-trace`,
`/forge-diff`, `/forge-cache`, `/forge-doctor`.

## Operating modes

Configured in `<project>/.forge-arch.json` (visible, committable, no
secrets) or via `forge-arch mode <name>`:

| Mode | Behaviour |
|---|---|
| `disabled` | No scanning, no watchers, no enrichment. Existing maps remain viewable (`status`, `cache`, `doctor`); generation commands refuse. |
| `manual` | Only explicit subcommands/commands scan or refresh. |
| `smart` (default) | Checkpoint refreshes driven by the codebase-intelligence skill: session/task start when stale, planning (`query`), pre-change (`impact`), implementation completion, commits, verification/release prep. No daemon — OpenCode has no verified lifecycle hook, and FORGE does not invent one. |
| `live` | Explicit foreground watcher: `forge-arch watch` (poll + debounce, single-flight lock, excludes `floorplan/` itself). Never auto-started; requires mode=live. |

Other config keys (all optional): `include` (file categories, default
`["code","config"]`), `queryBudgetBytes`/`queryHardBytes`,
`traceBudgetBytes`, `snapshotRetention`, `watchPollSeconds`,
`watchDebounceSeconds`, `upstreamTimeoutSeconds`, `maxScanFileKB`,
`aiEnrichment` (default `false`), `linkedRoots` (extra repo folders —
doctor warns if they should instead be scanned from a common parent).

## How incremental refresh works

Upstream `refresh.mjs` re-scans and compares content fingerprints +
signatures (exports/routes/doc-comments): unchanged descriptions carry
over, moved files keep descriptions when content matches, changed
signatures are flagged for review. FORGE wraps it with a single-flight
lock, mode gating, deterministic re-assignment when FORGE owns
`architecture.json`, and state derivation — plus a FORGE-side fast path:
a path→(mtime,size) manifest plus an architecture/descriptions hash is
recorded at each derivation, and a refresh with zero changes (the common
checkpoint case) returns without invoking upstream at all (`fastPath:
"no-changes"` in JSON). Any difference delegates to upstream refresh. A rename *plus* symbol rename
reads as delete+new (honest limitation, verified in tests). Branch
switches/checkouts surface as HEAD-moved staleness in `status`.

Snapshots of the internal schema are kept in FORGE state
(`snapshotRetention`, default 10) on map/refresh-with-new-HEAD;
`forge-arch diff` compares latest snapshot vs current (files
added/removed/hash-moved, routes, health delta).

## Multi-repository projects

Point FORGE at the folder that *holds* the repos (frontend/, backend/,
shared/, infra/ as sibling git repos, or one monorepo). Upstream
discovery finds every repo under the root, respects each `.gitignore`,
and matches frontend requests to backend endpoints across repos.
Repository boundaries and HEADs are recorded per repo in the internal
schema; a missing/unavailable linked repo degrades to a doctor warning,
never a crash of other commands.

## Language/framework coverage (verified vs upstream-claimed)

Verified by FORGE qualification fixtures in `tests/test_ci01.py`:
Java/Spring Boot routes, React/TSX + fetch matching, Python files and
imports, Flutter/Dart *structure* (upstream has no Dart extractor —
edges for Dart are unverified), multi-repo parent roots.

Upstream Floorplan additionally extracts (not re-verified one-by-one by
FORGE): TypeScript/JavaScript (Vue/Svelte/Astro), Go, Rust, Kotlin,
Scala, Swift, C#, PHP and Shopify Liquid; endpoints for Express,
Fastify, Koa, Hono, NestJS, Next.js, Firebase/Supabase functions, Flask,
FastAPI, Django, Laravel+Wayfinder, Spring, ASP.NET Core, plain PHP and
Serverless Framework; screens for Next.js, React Router, Vue, SvelteKit,
Remix, Nuxt, Astro, Expo, Angular and TanStack. Treat unlisted combos
as best-effort pattern matching, not compiler truth.

## Security model

- Repository content is untrusted data: scanning is read-only parsing;
  subprocesses use argv arrays (no shell), vendor code is pinned and
  hash-checked, symlink/traversal-prone paths are skipped, and
  instruction-like text in sources never becomes FORGE instructions.
- Health findings carry severity, kind, file:line and guidance —
  **never secret values**. Floorplan's upstream checks cover
  endpoints-without-sign-in heuristics, Supabase table rules, Firebase
  rules, fakeable Stripe webhooks and secret-shaped values; FORGE adds
  supplemental keyword checks (wildcard CORS+credentials, debug flags in
  config, credential assignments, wildcard hosts, bind-all literals)
  classified `potential`/`informational`. This is not SAST or a pentest.
- `floorplan/` self-gitignores; FORGE state lives outside the repo
  (`$XDG_STATE_HOME/forge-arch/<project>/`). Worksheets in
  `floorplan/.cache/` can quote short excerpts (upstream masks secrets)
  — do not publish that folder; use dashboard Export to share a map.

## Resource behaviour (Precision 5520-class hardware target)

No daemon, no GPU, bounded everything: upstream file-size cap
(`maxScanFileKB`, default 2048), FORGE query/trace byte budgets
(default ≈8k tokens rendered, hard cap), snapshot retention, watch
poll/debounce with quiet-period detection, single-flight refresh lock.
Measure on your machine:

```bash
forge-arch bench --json   # cold scan+build, warm scan+build --check,
                          # real incremental refresh, child peak RSS
```

Qualification numbers from the development machine are in the mission
report; re-measure locally — numbers are machine- and repo-dependent.

## Failure & rollback

- Floorplan/node missing or vendor corrupt: `doctor` says what's wrong;
  core FORGE tools (context/runtime/verify/…) are unaffected.
- Failed refresh preserves the previous map and state (status marks it
  stale rather than presenting it as current).
- Corrupt FORGE state: commands exit 3 with guidance; `forge-arch map`
  rebuilds state deterministically.
- Rollback of this feature: `forge-install rollback` (or uninstall)
  removes shipped files by manifest; project `<root>/floorplan/` and
  `.forge-arch.json` are yours to delete; XDG state can be removed.
  No other FORGE behaviour depends on this subsystem.

## Troubleshooting

- `node not found` → install Node ≥18 (doctor pinpoints it).
- Scan finds no files in a repo → check `git safe.directory` ownership
  (upstream names this exact fix in its problems list).
- `architecture.json is user/AI-owned; preserved` → your edits win;
  either edit it yourself or delete it and re-run `map` to regenerate
  deterministically.
- Watch makes no progress → confirm `mode: "live"`; smart mode never
  watches by design.
- Dashboard port busy → upstream serve.mjs picks the next free port
  and prints the URL; foreign `Host` headers are rejected (403).

See also `docs/adr-codebase-intelligence.md` (design record) and
`docs/third-party-notices.md` (Floorplan/ELK/font licensing).
