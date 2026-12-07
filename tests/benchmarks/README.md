# FORGE benchmark fixtures (Phase 01)

Five workloads B01-B05, each with deterministic seed fixture, requirements
(README.md), automated checks (checks.py), and a reference solution overlay
(solution/) used only to prove the checks can pass - never as model output.

Run deterministically (no model inference):

  tools/forge-bench --mode deterministic --out tests/benchmarks/results.json

Model-driven mode (requires an authorised OpenCode model session and a
future harness integration):

  tools/forge-bench --mode model

records every workload as NOT RUN with null metrics. Shell/check timings
from deterministic mode measure the harness only and must never be
reported as AI engineering speed. Metrics schema (model mode):
wall_clock_s, time_to_first_implementation_s, model_requests, tool_calls,
prompt_bytes, tokens {input, output, reasoning}, reported_cost_usd,
delegation_overhead (description or null), rate_limit_incidents,
acceptance {passed, total}, regression_tests_passed, human_interventions.

P08 extension (protocol v1): manifest.json freezes B01-B12 (B06 refactor,
B07 validation, B08 context-heavy with 120 distractors, B09 security,
B10 interruption idempotency, B11 false-DONE/integrity, B12 integrated
slice), each with fixture/solution/defective overlays and oracle
checks.py. New engine: forge-bench validate/list/plan/run/status/
resume/report/compare/export/audit/prune (fixture mode default, zero
dispatch; live adapter BLOCKED/NOT RUN until authorised and eligible).
Legacy --mode deterministic|model over B01-B05 is unchanged. See
docs/benchmark.md and docs/adr-benchmark.md. Fixture timings measure
the harness only, never agent performance.
