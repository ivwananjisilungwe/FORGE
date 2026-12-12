# OpenCode Compatibility Matrix (Phase 01)

Evidence grades: VERIFIED (exercised locally), DOCUMENTED
(official V2 docs/schema, not exercised), EXPERIMENTAL (present but
unstable/dev), UNSUPPORTED (shown not to work for the stated purpose).

| Environment / mechanism | Grade | Evidence |
|---|---|---|
| Rune desktop service (opencode-rune dev-541 + bundled server dev-1403) | VERIFIED | Live API: agent registry, model list, sessions (P00) |
| Bundled CLI serve (dev-1403) with temp XDG | VERIFIED (partial) | Starts, auth, /api/info OK; file-agent registry returned [] even for a known-good control file - agent loading via this mode UNVERIFIED |
| Legacy standalone CLI 1.x (on PATH) | UNSUPPORTED for DB/session/agent ops | Database schema mismatch reproduced; lacks V2 service/api subcommands. Version probes only (forge-doctor warns) |
| Agent files agents/*.md (flat dir) | VERIFIED | Real installation loads file agents; distributable files mirror format |
| Distributable agent library in a clean environment | VERIFIED (P02) | `--standalone debug agents` in a fresh HOME: all 18 FORGE agents resolved with their permission rules |
| Project-level .opencode/agents/ discovery | VERIFIED (P02) | Project-only HOME: project agents discovered and resolved by the live service |
| Agent files in subdirectories | UNVERIFIED | Runtime loading not confirmed; staging therefore FLATTENS into agents/ |
| Skills skills/*/SKILL.md | VERIFIED | Discovery + selection tested (forge-skills, 12 skills) |
| Commands commands/*.md | DOCUMENTED | File-based commands are supported; FORGE ships none and never requires them |
| Permissions (ordered allow/deny/ask) | VERIFIED mechanism, live prompts NOT RUN | Docs+schema+live files; ask/deny interaction needs model session |
| subagent_depth (default 1) + subagent deny rule | VERIFIED | Schema description + distributable specialist files |
| MCP servers (mcp.servers) | VERIFIED configured | MCP configuration supported; distributable ships none |
| Plugins (Plugin.define/setup) | DOCUMENTED | Official plugin docs; no tool-execution interception hook found - runtime authz hook UNVERIFIED, none invented |
| SDK (@opencode/client, sessions.create/prompt, AbortSignal) | DOCUMENTED | Official SDK docs; not exercised by FORGE |
| Provider/model config (providerID/modelID, per-agent model:) | VERIFIED supported, intentionally unused | Distributable agents omit model pins; users keep own providers |
| Direct OpenCode DB schema dependence | UNSUPPORTED (by design) | forge-doctor never reads the DB; avoids schema coupling |

| forge-verify (P06) | VERIFIED (Linux, offline) | Typed plans, operator policy templates, digest-bound evidence; stdlib only |
| forge-interact (P07) | VERIFIED (Linux, offline) | Read-mostly projection of runtime/intelligence/verify state; no approval channel; stdlib only |
| forge-bench (P08) | VERIFIED (Linux, offline) | Manifest-driven fixture benchmark B01-B12, evidence-separated metrics; live comparison BLOCKED on quota; stdlib only |
| forge facade (P09) | VERIFIED (Linux, offline) | Optional thin delegation facade: readiness/inventory/project/diagnose; read-only by default; stdlib only |
| forge-context (P04) | VERIFIED (Linux) | Offline lexical index/packs; stdlib only; no provider calls |
| forge-arch / Floorplan vendored runtime (CI01) | VERIFIED (Linux, Node 18+) | Pinned Floorplan 0.11.0 @94f81b4 (MIT), checksum-verified vendor tree, subprocess `--json --unattended` adapter; deterministic scan/build/refresh (zero tokens), localhost dashboard (127.0.0.1 + Host check), incremental fingerprints; Spring Boot + React/TS + Python + Flutter-structure + multi-repo fixtures in tests/test_ci01.py. Upstream Claude/Codex plugin surfaces NOT used (not OpenCode mechanisms) |
| /forge-* commands (CI01) | DOCUMENTED mechanism, installer-verified | distribution/commands/forge-*.md follow the exact /workflow pattern (agent forge, subagent false, $ARGUMENTS untrusted); installer ships all 10 (tests/test_ci01.py). Live host-discovery probe (opencode debug config) was unavailable in the qualification environment (managed-service port busy; this host build's debug config lists sources only) — same limitation as the P11X /workflow probe on this machine; re-run test_host_discovers_forge_commands on a host where debug config resolves commands |

Detection: tools/forge-doctor implements this matrix at runtime
(binaries, versions, config/data dirs, counts, warnings). Rune-specific
paths are detected when present but nothing in the distributable package
requires Rune: a stock OpenCode install with agents/+skills/ config
directories suffices for the agent library; tools are bash/python3.
