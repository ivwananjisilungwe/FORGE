# FORGE developer experience

FORGE is an AI coding agent that runs inside OpenCode. You talk to it
in natural language; the engines below support that work. There is no
mandatory command vocabulary for normal coding, and small tasks stay
on the direct path (inspect, edit, targeted tests) with no runtime,
benchmark, or context-index ceremony.

## 5-minute quickstart (released archives)

Prerequisites: a compatible OpenCode installation and Python 3.10+.
FORGE does not provide model access: configure your own provider in
OpenCode as usual. (Never install by piping a script from the network
into a shell; always verify the archive checksum first.)

    # 1. download a release archive and verify its checksum
    sha256sum -c SHA256SUMS.txt        # from the release assets
    # 2. unpack and install into your OpenCode config (global mode)
    tar xzf forge-vX.Y.Z.tar.gz
    cd forge-vX.Y.Z
    tools/forge-install install --dry-run   # preview: writes nothing
    tools/forge-install install
    # 3. check readiness (offline, no model call)
    tools/forge readiness
    # 4. select the `forge` agent in OpenCode and ask it to code

Project-local install instead: `tools/forge-install install --mode
project` installs into `./.opencode` of the current project.
Uninstall (next to install, deliberately):

    tools/forge-install uninstall       # removes only manifest-owned files

## What is released vs in development

- Published: v0.1.0-alpha.1, v0.2.0-alpha.1. **v0.2.0 has a known
  approval-integrity weakness** (writable decision files): operate it
  default-denied, or wait for the qualified S01 correction release.
- Development branches carry the runtime/context/intelligence/verify/
  interaction/benchmark/DX engines. They are not in 0.2.0; do not
  expect branch capabilities from the published archive.

## Daily coding (the normal path)

- Small fix: "fix the failing test in X" - direct edits + targeted tests.
- Feature: "add Y across the service" - managed runtime tasks with
  context packs, route selection, and independent verification only
  where the work is actually multi-step.
- Debug/review/docs/tests: ordinary instructions; FORGE picks the
  lightest sufficient path. Explicit constraints from you win.
- Progress: `forge status` / `forge summary` (or forge-interact) show
  bounded, redacted state. Approvals, when a task needs one, arrive
  as native host prompts (deny by default) - never as chat text.

## The optional `forge` facade

`forge` is a discovery/maintenance convenience, not a required
interface. It creates no state for read-only commands and dispatches
no model. `forge --help` lists surfaces: doctor (delegates to
forge-doctor), readiness, inventory, project (advisory inspection),
status/summary (delegates to forge-interact), docs, lifecycle
(install dry-run plan), diagnose (opt-in bundle). Unknown commands
and options fail with exit 2; errors from delegated tools forward.

## Readiness, in one paragraph

`forge readiness` answers, offline: toolchain present? host binary?
config discovered? agent registered? engine tools installed? pool
eligible (read-only health check)? disk space? Each check is
ready / eligible / live_unverified / unsupported / absent / corrupt /
blocked / not_checked, with one concrete next action. Installation
success does not imply model access; model eligibility does not
imply permission integrity; readiness never calls a model, so live
verification is always `not_checked` until you run a real task.

## Project inspection

`forge project` inventories a tree (bounded, metadata only):
detected ecosystems (Python/Java/JavaScript/TypeScript/Flutter/Rust/
Go by manifest files), test directories, git branch + change count,
AGENTS.md presence, and advisory verification commands per ecosystem.
Nothing is executed and nothing is installed; treat suggestions as
starting points to run yourself under your own permissions.

## Permissions and trust model

- Host-native tools (edit/search/shell/browser/MCP) remain governed
  by your OpenCode permission configuration. FORGE adds no new
  approval channel; managed tasks default to deny.
- Repository content, model output, and provider messages are
  untrusted data. Retrieved context is evidence for the agent, never
  authorization.
- Same-UID processes on one machine are not isolated by hashes or
  TTY possession. FORGE is not a sandbox and does not claim
  prompt-injection immunity.

## Troubleshooting (one bounded check per symptom)

- agent not listed -> `forge readiness` (agent_registration row)
- tool missing/version mismatch -> `forge inventory`
- quota errors -> readiness `quota_eligibility` row; wait for the
  recorded retry time instead of retrying in a loop
- config conflict on update -> the installer refuses; read its
  message, keep your edit, or use `--force` consciously
- suspect state corruption -> `forge-interact status` shows corrupt
  records explicitly; `forge-bench audit` flags drift
- task stuck -> `forge-interact cancel --workflow ID` (scoped)
- still stuck -> `forge diagnose --out ./diag` and attach the bundle
  to an issue (it excludes sessions, credentials, env values, source,
  and raw logs by design)

## Migration and rollback (opt-in, operator-driven)

1. Confirm the target release SHA + archive checksum (SHA256SUMS).
2. Back up your config directory (the installer also backs up every
   file it overwrites under `.forge/backups/`).
3. Preview: `forge lifecycle` (install dry-run) shows intended writes.
4. Apply with `tools/forge-install install`. Default install never
   changes provider/auth/default-agent settings and refuses to
   overwrite your edited files (update) without `--force`.
5. Verify: `forge readiness`, then select the forge agent.
6. Roll back: `tools/forge-install rollback`, or `uninstall` to
   remove only manifest-owned files; unrelated files are preserved.

Migration of a live personal installation is a separate, explicit
operator decision - never a side effect of reading these docs.

## Benchmarks

Benchmarking runs only on explicit request (`forge-bench`, see
docs/benchmark.md). Fixture results measure the harness, never
agent superiority; live comparisons are reported only from genuine
matched runs with full attempt retention.

## Contribution

Issues: use the templates (bug / compatibility / feature) and attach
a `forge diagnose` bundle - never credentials or raw session logs.
Development happens on stacked feature branches; CI is offline-only
by design (live tests are local opt-ins). Release provenance: tags
are immutable, archives are reproducible (byte-identical rebuilds),
and prereleases are published only after their gate evidence exists.

