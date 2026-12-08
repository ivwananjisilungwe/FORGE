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
  forge-runtime run --plan plan.json --workspace . --state-root .forge/runtime-state --detach
  forge-runtime collect --state-root .forge/runtime-state --workflow WF --json
  forge-runtime wait --state-root .forge/runtime-state --workflow WF --any --timeout 30 --json
  forge-runtime status --state-root .forge/runtime-state --workflow WF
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

## Adaptive concurrency and non-blocking coordination (P11X)

Concurrency is adaptive: an explicit `limits.max_parallel` (1-16) is a hard
operator upper bound and legacy cap-1/2 plans keep their exact semantics.
Without an explicit cap the controller starts conservatively at 2, scales up
one step per completed batch while queued work exists and resources are
healthy (host ceiling 8 on this laptop class, absolute ceiling 16), and scales
down by ceasing admissions under load/memory/disk pressure - it never cancels
running work to shrink. Every scale decision is recorded in the workflow state
(`adaptive.scale_events`) with its reason; `adaptive.final_cap` is reported.
Tasks without declared write scopes remain conservatively serialized.

Non-blocking coordination (real process lifecycle, not a shell "&"):

    forge-runtime run --plan P --workspace W --state-root S --detach
        # durably admits an owned coordinator; prints a handle
        # {workflow_id, coordinator{pid,start_ticks,plan_digest}, state, log}
    forge-runtime collect --state-root S --workflow ID --json
        # non-blocking snapshot (exit 3 = partial, nothing completed yet)
    forge-runtime wait --state-root S --workflow ID [--any] [--timeout N] --json
        # bounded; waits for one completed task (--any) or the workflow;
        # exponential backoff, no busy spin; deadline returns typed partial
    forge-runtime cancel --state-root S --workflow ID
    forge-runtime resume --plan P --workspace W --state-root S

The coordinator is identified by pid + kernel start time (forged or recycled
pid records are rejected). Cancellation uses the existing cancel.request file;
the coordinator's deadline comes from the plan. The primary agent keeps
working while workers run; results are integrated as dependencies complete
(no all-worker barrier).
