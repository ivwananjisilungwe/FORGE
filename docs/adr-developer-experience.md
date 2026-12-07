# ADR 0007: FORGE developer experience (P09)

Status: accepted for 0.9.0-alpha.1 (pending live qualification for
the live journeys; offline DX surface is qualified by D01-D20).

Decision: FORGE remains an agent first. The host chat is the main
interface; engines stay optional support. A thin optional facade
`forge` (tools/forge) delegates to the existing authoritative tools
(forge-install, forge-doctor, forge-interact, forge-bench,
forge-runtime) via validated argv lists only - never shell strings,
never a second scheduler, installer, or permission system. The
facade adds three read-mostly capabilities the engines lacked:
a fast offline readiness projection, advisory project inspection,
and an opt-in bounded diagnostic bundle. First-run success is
measured as: install -> discover agent -> readiness -> normal
natural-language coding. Installation, model eligibility, and
permission integrity are reported as separate states; none implies
the others.

Alternatives rejected: a TUI/dashboard (heavyweight, splits the
interface), extending forge-doctor into the facade (doctor must
stay a pure detector; facade doctor delegates to it one-way),
auto-running project tooling on inspection (unsafe; detection is
advisory only), executing the private-install migration in P09
(opt-in operator operation; rehearsed only on disposable replicas).

Compatibility: additive tool + docs; existing CLI contracts and
state schemas unchanged; facade read-only commands create no state
and dispatch no model; prompt gain is one short section-15 clause
within the existing 11,249 B budget.

