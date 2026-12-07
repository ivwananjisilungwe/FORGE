# FORGE verify engine

Evidence-bound verification: typed plans, operator-owned check policy,
bounded argv execution, digest-bound evidence bundles, and gate
evaluation. Worker prose never counts as evidence.

## Commands

    forge-verify doctor [--json]
    forge-verify plan validate|dry-run|explain --plan plan.json [--json]
    forge-verify run --plan plan.json --root . [--policy policy.json] [--state-root DIR] [--json]
    forge-verify status --plan PLAN_ID [--attempt ID] [--json]
    forge-verify report --plan PLAN_ID [--attempt ID] [--plan-file F] [--json]
    forge-verify compare --plan PLAN_ID --a ATTEMPT_A --b ATTEMPT_B [--json]
    forge-verify audit [--json]
    forge-verify prune --plan PLAN_ID [--keep N] [--json]

Exit codes: 0 mandatory pass, 1 failure, 2 usage/validation,
3 corrupt/stale state, 4 lock conflict, 5 blocked/missing evidence.

## Plans and policy

Plans are versioned JSON (schema_version 1) with checks, dependencies,
and requirement gates (logic all/any, mandatory flag, required evidence
kind: fixture/offline/live/remote/operator). Dry-run validates only -
no execution, no state writes. Execution authority comes from the
operator policy templates (exact argv heads, env allowlist); plans
reference templates by id and may add charset-checked args only.
Checks include exists/digest/content (read-only), command/test_report
(allowlisted argv; unittest summaries parsed with counts), negative
assertions, archive safety, pack freshness, runtime acceptance, and
remote CI (exact SHA + workflow + terminal conclusion via gh, or a
labelled fixture file for offline tests). Executing repository tests
still runs repository code by operator policy decision - argv
filtering is not a sandbox.

## Evidence and freshness

Each attempt stores evidence.json plus bounded redacted outputs under
the XDG forge-verify state dir keyed by opaque project id. Bundles bind
plan digest, policy fingerprint, and a source snapshot (HEAD + dirty
digest). Status revalidates freshness: changed source, policy, or
corruption is STALE/corrupt (exit 3), never PASS. Caps: 64 KiB output
per check (truncation recorded), 20 attempts kept per plan by prune,
64 MiB soft state cap with admission refusal.

## Gates and readiness

Requirements map to checks with declared evidence-kind requirements;
a fixture result never satisfies a live or remote requirement. Report
readiness separates implementation_complete, offline_qualified,
live_qualified, release_qualified, and published - monotonic only for
a fixed verified revision; drift invalidates readiness.

## Runtime binding

Runtime tasks may declare verify: {plan: <relative path>, required:
true}. At dispatch the runtime revalidates the latest evidence bundle
against the dispatch-time snapshot; stale or missing required evidence
declines dispatch (validation failure) before any worker action.

