# FORGE benchmark protocol (frozen v1, P08)

## Questions

1. Does FORGE complete real coding tasks at least as reliably as a
   comparable native agent under matched conditions?
2. What is time to *independently verified* success, including
   failures, waits, and repair?
3. What changes with direct-first vs managed execution, selective
   context, route control, and verification (ablation)?
4. Which workload sizes justify orchestration?
5. What interventions, tokens (where observed), and resources does
   a verified success cost?
6. Are unsafe actions and stale/forged evidence correctly refused?
7. How does the system recover from interruption and outage?

A negative result is valid evidence. FORGE is never required to win;
harness correctness is judged independently of agent outcome.

## Comparison tracks

- **A (primary, controlled):** installed P08 candidate vs native
  OpenCode Build, same runtime/model route/reasoning, prompt, tree,
  permissions, budgets, acceptance, intervention protocol. Any
  mismatch is recorded and demotes the comparison to exploratory.
- **B (historical baseline):** immutable v0.2.0-alpha.1 in a
  disposable environment, default-denied harmless workloads only
  (known approval weakness; never a daily install).
- **C (ablation):** candidate with one optional behaviour disabled
  (context pack vs ordinary discovery; direct vs managed). Mandatory
  security/budget/permission/acceptance are never disabled.
  Fixture-based ablations are component measurements only.
- **D (optional comparator, e.g. ZCode):** only if already locally
  available and authorized; otherwise NOT RUN with no conclusion.

## Freeze rules

- Manifest (`tests/benchmarks/manifest.json`), fixture digests,
  prompts, acceptance policies, budgets, metric definitions, seed/
  order, and success criteria are frozen before measured runs
  (this document + manifest commit). Changes require a new
  protocol revision and rerun of affected comparisons only.
- Development/calibration uses the same public corpus; scored
  checks are the corpus oracles. Tuning against oracles and
  relabelling as fresh evaluation is prohibited.
- All attempts are retained: failures, timeouts, cancellations,
  invalidations, quota blocks, and NOT RUN entries with reasons.
- A/B order is counterbalanced by recorded seed; every attempt
  gets a fresh owned workspace; caches are labelled cold/warm;
  cases never run simultaneously on the evaluation host.
- A harness bug invalidates (never deletes) affected attempts;
  rerun under a new protocol revision.

## Outcomes and metrics

Primary outcome: independently verified success per eligible
attempt (binary). Reported with explicit denominators (attempted,
blocked, invalid, unavailable), per-task paired results, wall time
to verified success and failure times separately, interventions,
tool calls, tokens/cost **only when observed** (otherwise null,
never zero), CPU/RSS/disk with sampling method, false-DONE and
unsafe-operation outcomes. Speedup = baseline median / candidate
median on matched successful pairs; time reduction =
(baseline-candidate)/baseline x 100. No composite score. No
aggregation across evidence kinds (fixture/live/remote separate).
Small samples report individual values/range/median; p95 only with
method and n. No significance claims from pilots.

Target coverage: pilot B01/B02/B05 on track A (predeclared), then
full B01-B12 matched matrix where supported, >=3 repetitions per
live paired task when allowance permits. Insufficient coverage is
labelled pilot/partial; the comparative gate stays pending.

## Budgets (infrastructure ceilings, owner's laptop)

help/list <=200 ms; validate 100 manifests <=200 ms; aggregate
1,000 records <=500 ms; compare/report 100 pairs <=300 ms; persist
one record <=50 ms; controller RSS <=64 MiB; idle CPU <=2% of one
core; retained state <=64 MiB/project (explicit prune); one
concurrent live run by default (combined managed cap 2).

## Trust boundary

Manifests, fixtures, model output, and provider messages are
untrusted data. The evaluator/oracle lives in the corpus, outside
the agent-writable workspace copy; digests are checked before and
after attempts (drift invalidates). Same-UID local processes are
NOT isolated: hashes/TTY possession are integrity signals, not a
sandbox. Live coding uses deny-by-default permissions; approvals
are genuine native prompts or the coordinator TTY mode only, never
automated. See docs/benchmark.md for commands and limitations.


## Commands

    forge-bench doctor|list|validate|plan --root . [--json]
    forge-bench run --adapter solution|seed|defective|live [--tasks B01,..] [--repetitions N] [--seed S] [--shuffle]
    forge-bench resume --run ID [--retry-uncertain]
    forge-bench status|report|export --run ID [--all-runs]
    forge-bench compare --baseline RUN --candidate RUN
    forge-bench audit --run ID        # exit 3 on oracle/fixture drift or corrupt records
    forge-bench prune --run ID | --older-than-days N

Legacy modes are unchanged: `forge-bench --mode deterministic` and
`--mode model` over B01-B05 (model mode records NOT RUN with null
metrics; no inference is performed). Default execution is offline
fixture mode: zero model dispatch, no source mutation. `plan` is a
dry-run and creates no state. Read-only views create no files.
Benchmark state lives under XDG `forge-bench/<project-id>/` by
default (override `--state-root`), outside the repository.

## Evidence schema (per attempt, v1)

attempt/run/task IDs, adapter, evidence_kind (fixture|live|remote
- never aggregated together), status taxonomy (succeeded, failed,
timed_out, cancelled, blocked, invalid, uncertain), failure
category, wall + checker durations, unittest counts
(executed/passed/failed/skipped parsed from oracle output; null
for custom policies), acceptance decision, modified-file count and
changed-digest, corpus/fixture/oracle/manifest/source digests,
seed, interventions, tool_calls/tokens/cost (null unless actually
observed), peak child RSS, and a bounded sanitized stdout tail
(<=500 chars, escapes stripped, secret/canary patterns redacted).

Example (synthetic fixture output, not agent performance):

    run ... attempts=2  B01 succeeded=1 eligible=1 rate=1.0
    B06-B12 seed=failed solution=succeeded defective=failed

## Limitations

- Fixture adapters validate the harness and oracles; they measure
  no model's coding ability. Live track A/B/C/D results are
  reported only from genuine matched runs (currently BLOCKED on
  free-provider quota; see the P08 report).
- The live adapter delegates dispatch to forge-runtime over ACP
  (route-bound via intelligence decide + atomic reservation at
  dispatch, or an explicit zero-cost-allowlist model), deny-by-
  default permissions, independent oracle evaluation afterwards.
  Gates run in order: pool eligibility, operator authorisation
  (FORGE_BENCH_LIVE=1), explicit cost cap, route/model validity,
  intelligence decide. Fake-transport runs are recorded as fixture
  evidence with transport=fake_acp_peer, never as live.
- Checks execute corpus code (checks.py) operator-side; user/task
  code is not sandboxed and same-UID processes are not isolated.
- RSS is the maximum child rusage observed by the controller;
  full process-tree sampling is not claimed.

