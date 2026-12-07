# ADR 0001: FORGE runtime (P03)

Status: accepted for 0.2.0-alpha.1. Context: P02 shipped prompt-directed
orchestration only. P03 adds a real, bounded execution runtime without
inventing unsupported OpenCode hooks.

Decision: a stdlib-only Python CLI, tools/forge-runtime, run as a
short-lived coordinator process (no daemon, no database).

- Plan: versioned JSON (schema_version 1), strictly validated as
  untrusted data before any side effect. Unknown keys/actions rejected.
- Coordinator API: CLI subcommands plan/run/status/resume/cancel/
  approve/reject/doctor/cleanup with JSON output and stable exit codes.
- Worker adapters: (1) deterministic fixture adapter (tests only,
  structured file/sleep/fault actions, no shell strings); (2) live ACP
  adapter driving 'opencode acp' - the supported protocol already used
  for P02 permission qualification - one session per task, native
  permission requests forwarded to the operator, never auto-approved.
- Enforcement scope: runtime-managed tasks only. The runtime does not
  intercept arbitrary OpenCode tool calls and is not a sandbox.
- State: per-workflow directory with atomic JSON checkpoints (tmp +
  fsync + rename), bounded JSONL event log, flock coordinator lease.
  No transcripts or secrets stored; outputs are bounded summaries.
- Concurrency: hard cap 2 workers, semaphore-equivalent admission in
  the scheduler loop; write-scope conflicts force sequential strategy.
- Budgets: default spend cap USD 0; live tasks must name a zero-cost
  model from the allowlist or an explicit positive cap with observed
  usage accounting (unknown usage stays null).

Alternatives rejected: bespoke HTTP server (new attack surface, needs
auth), in-agent prompt-only scheduling (P02 status quo, unenforced),
external workflow engine dependency (heavy, against disk/zero-spend
constraints).

Consequences: the primary agent invokes the runtime through its normal
shell tool (native ask applies) when a validated plan warrants it;
simple tasks stay on the direct path with no scheduler involvement.
