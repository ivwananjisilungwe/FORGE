# FORGE runtime

The runtime (tools/forge-runtime) is a bounded, short-lived coordinator
that executes a validated workflow plan through the fixture adapter
(deterministic tests) or the live ACP adapter (real OpenCode sessions).
It is not a daemon, dashboard, database, or sandbox. Enforcement scope
is runtime-managed tasks only.

## Invocation from the primary agent

Simple tasks stay direct: the agent implements them itself. When a task
warrants structure (dependencies, parallelism, retries, checkpoints),
the primary agent writes a plan JSON file, validates it, and runs it
through its normal shell tool (native permission ask applies):

  forge-runtime plan explain --plan plan.json
  forge-runtime run --plan plan.json --workspace . --state-root .forge/runtime-state
  forge-runtime status --state-root .forge/runtime-state --workflowizes WF
  forge-runtime resume --plan plan.json --workspace . --state-root .forge/runtime-state
  forge-runtime cancel --state-root .forge/runtime-state --workflow WF

No slash commands or manual mode selection are needed by users.

## Plans

Versioned schema (schema_version 1). See examples/ in this repository.
Plans are untrusted input: strict validation rejects unknown fields,
duplicate/cyclic/unknown dependencies, path traversal, oversized plans,
unknown actions, invalid ranges, and paid models under a zero spend cap.
Validation completes before any side effect; plan dry-run writes nothing.

## Strategy selection (explainable, code-enforced)

- 1 task: direct. Dependency chain: sequential.
- Independent tasks with declared disjoint write scopes: concurrent,
  cap = min(2, limits.max_parallel, resource cap).
- Unknown or overlapping write scopes: sequential fallback (recorded).
- Resource pressure (load/memory/disk) reduces the cap to 1 or pauses
  dispatch with a recorded reason. Decision traces are stored in state.

## Adapters

- fixture: structured file/sleep/fault actions for deterministic tests.
  Speaks no shell. Marked fixture-only; never used for live claims.
- acp: drives 'opencode acp' - one session per task, native permission
  requests handled per limits.approval_mode (see below), bounded output
  summaries, observed usage or explicit unknowns.

## Approval integrity (P03-S01)

Approval-required actions in runtime-managed tasks are **denied by
default** (limits.approval_mode: "deny"). The only alternative is
"tty": the coordinator prompts on its own controlling terminal
(/dev/tty) with a per-request digest binding workflow/task/attempt/
operation; the operator must type exactly approve-<digest> or
reject-<digest> before expiry. There is no file- or CLI-based approval
channel: decision files written by agents or scripts are ignored, and
the approve/reject subcommands are disabled. Workers are spawned
without a controlling terminal, so they cannot answer their own
requests. allow_always is never selected. Tasks denied at the permission
step fail as permission_declined and are never retried. Plans that omit
approval_mode get the deny default (safe migration from 0.2.0).

## State, recovery, retries

Atomic checkpoints (fsync + rename), bounded event log, one coordinator
per workflow (flock lease). Resume never repeats validated completed
work; interrupted non-idempotent tasks block as uncertain until the
operator confirms with --confirm-task. Retries apply only to transient
categories (429/provider unavailable, or idempotent timeouts/crashes)
with capped backoff, jitter, Retry-After honored, and a shared provider
cooldown. Permission denials and auth failures are never retried.

## Exit codes

0 success, 1 task failure, 2 usage/validation, 3 blocked/budget,
4 lock conflict, 5 cancelled.

## Limits

Patterns are enforced only where the runtime checks them; this is not an
OS sandbox. Live cancellation is best-effort via ACP session/cancel plus
owned-process termination. Costs are recorded only when the provider
reports them; otherwise they remain explicitly unknown.
