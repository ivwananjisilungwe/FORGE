# ADR 0005: FORGE interaction engine (P07)

Status: accepted for 0.4.0-alpha.2 (pending live qualification).

Decision: a read-mostly terminal projection, tools/forge-interact, over
existing authoritative state (runtime state.json/events.jsonl,
intelligence health/graphs, verify bundles, context index metadata).
It is not a second scheduler, router, verifier, approval service, or
database, and it never invents host events: direct host execution is
labelled host-managed/unobservable where no engine state exists.

- Normalized schema v1 events: per-source sequence offsets, ts,
  provenance, mapped state, reason, evidence reference. Reasons are
  allowlisted failure categories (unknown -> other); worker summary/
  detail free text is never rendered. Unknown metrics stay null;
  missing records are not success.
- Tail/watch: incremental byte offsets, partial-line buffering,
  rotation gap detection, dedupe by offset, <=4 refreshes/sec,
  finite by default (stops at terminal state or --max-seconds).
- Rendering: one projection feeds text and JSON; width-aware plain
  text, ANSI only on TTY without NO_COLOR, ASCII-safe sanitization of
  untrusted strings (escape/control/bidi stripping, truncation).
- Controls: read-only by default. The only mutating operations are
  scoped delegates to the existing runtime CLI (cancel/resume) with
  exact workflow identity validation. No approval channel of any
  kind in this tool (P03-S01 preserved): approvals remain native
  OpenCode prompts or the coordinator TTY mode.

Alternatives rejected: TUI framework/dashboard (heavyweight,
https://forge.dev dependency risk), polling subprocesses per refresh
(wasteful; direct file reads with offsets instead), invented host
event hooks (unsupported by the bundled runtime).

Compatibility: additive tool + docs; existing state schemas unchanged;
unknown/newer field values render as unknown rather than failing.

