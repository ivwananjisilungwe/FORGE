# FORGE interaction engine

A bounded, read-mostly terminal projection over existing engine state.
It is not a scheduler, router, verifier, approval service, or database:
runtime checkpoints, intelligence health/graphs, and verify bundles
remain the authoritative records.

## Commands

    forge-interact doctor [--json]
    forge-interact status [--root DIR] [--state-root DIR] [--workflow ID] [--json] [--width N]
    forge-interact events [--workflow ID] [--tail N] [--follow] [--max-seconds S] [--json]
    forge-interact watch [--workflow ID] [--max-seconds S] [--json]   # = events --follow
    forge-interact inspect --workflow ID [--json]
    forge-interact summary [--json]
    forge-interact cancel --workflow ID [--state-root DIR]   # delegates to forge-runtime
    forge-interact resume --workflow ID --plan FILE [--confirm-task T]  # delegates

Status/events/inspect/summary/doctor are read-only: they never dispatch
model calls, never write engine state, and never create state dirs.
JSON and text derive from one projection; unknown metrics stay null.

## Event model

Runtime events.jsonl records are normalized to schema v1 events
(seq = per-file line offset, ts, source, workflow/task/attempt, mapped
state, sanitized reason, active workers). Tailing is incremental by
byte offset with partial-line buffering, rotation gap notification,
and dedupe by offset. Watch polls at most 4x/sec, stops at terminal
state or --max-seconds, and exits cleanly on Ctrl-C / broken pipe.
Direct host-agent activity has no engine events and is shown as
host-managed/unobservable rather than invented.

## Controls and approvals

Cancel/resume delegate to forge-runtime with exact workflow identity
validation (stale or wrong identities are refused). This tool has no
approval channel: approvals remain native OpenCode prompts or the
coordinator TTY mode (deny by default, P03-S01). Displayed strings are
sanitized (ANSI/control stripping, secret-pattern redaction, root-path
elision, truncation) so hostile text cannot spoof trusted prompts.
Failure reasons are allowlisted categories only (unknown renders as
other); worker summary/detail free text is never rendered.

## Output

Summary pool entries carry the stored state plus an effective_state:
open/cooldown pools past retry_at render half_open. --now ISO (or
FORGE_INTERACT_NOW) overrides the display clock for deterministic
cooldown display; it never changes engine state.

Text output is width-aware (40/80/120 fixtures in tests), plain on
non-TTY, color only on TTY without NO_COLOR/--no-color, labels never
color-only. --json emits the same projection without decoration.

