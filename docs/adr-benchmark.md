# ADR 0006: FORGE benchmark engine (P08)

Status: accepted for 0.5.0-alpha.1 (offline qualification; live comparison BLOCKED on quota).

Decision: extend the existing tools/forge-bench harness (legacy
--mode deterministic/model over B01-B05 preserved byte-for-byte in
contract) with a manifest-driven engine: strict typed manifest,
fixture/live evidence separation, owned disposable workspaces,
independent evaluator (corpus checks.py = oracle), atomic
checkpointed attempts under an XDG state root, and pure-function
metrics/report/compare. Live agent comparison is an explicit
protocol track, never implied by fixture timings; unsupported
comparators record NOT RUN. No daemon, dashboard, network, or new
dependency; execution of checks reuses the legacy corpus pattern
(operator-side checks.py, bounded output) and never lets worker
output satisfy acceptance.

Alternatives rejected: rewriting the harness (breaks B01-B05
evidence continuity), shell-script runner (no typed evidence,
unsafe argv handling), composite scoring (hides per-task outcomes;
reported only if predeclared - it is not), live-only design
(unusable while quota is closed; fixture mode qualifies the engine).

Compatibility: legacy CLI/output schema unchanged for B01-B05;
new subcommands (doctor/list/validate/plan/run/status/resume/
report/compare/export/audit/prune) are additive; benchmark state
stays outside the repository by default.

