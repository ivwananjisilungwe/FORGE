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
