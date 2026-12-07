# FORGE context engine

Bounded, offline repository intelligence: discovery, eligibility policy,
lexical index, explainable query ranking, budgeted context packs, and
capped per-task memory. No daemon, database, embeddings, or provider
calls. Deterministic operations need no network and no model.

## Quick start

    forge-context refresh --root .            # build/update index (owned state only)
    forge-context query "Store total" --root .
    forge-context pack --root . --task t1 --objective "Fix totals" --q "Store total" --out pack.json
    forge-context inspect --root .
    forge-context doctor --root .

State lives in the XDG state dir (or --state-root) keyed by an opaque
project id; it is never part of installs, archives, or commits.
Uninstalling FORGE does not delete context state. Remove it explicitly:

    forge-context invalidate --root .         # drop index (owned state only)
    forge-context memory clear --root . --task t1

## What gets indexed

Tracked Git files by default (untracked only with --include-untracked,
still policy-checked), or a bounded walk for non-Git roots. Excluded:
secret-named files (.env*, keys, credentials), files whose content
matches credential patterns, binaries, files over 256 KiB, generated/
vendor/cache directories, symlinks, nested repositories. Safe example
templates (*.example/*.sample/*.template) may be indexed after the same
content scan. Exclusion reasons are counted, secret values never stored.

## Queries and packs

Ranking is lexical and explainable (exact symbols via ast for Python,
labelled regex heuristics elsewhere; path and test/source relationship
matches; dirty-file hint). It is not semantic search and not a call
graph. Packs are versioned JSON with per-excerpt provenance (relative
paths only; digests revalidate freshness at runtime dispatch). Defaults:
at most 8 files, 12 excerpts, 32 KiB serialized, 8,000 estimated tokens
(bytes/4 heuristic, labelled as an estimate). Repository text inside
packs is untrusted data - never instructions, never authorization
(see runtime approval modes in docs/runtime.md).

## Memory

Per-project, per-task structured entries (fact/decision/constraint/
issue/next_step) with provenance (operator/evidence/agent_inference),
confidence (verified requires evidence + source reference), caps
(200 entries, 512 KiB), dedupe, prune, and explicit clear. No chat
transcripts, tool output, reasoning, or secrets are stored. Memory
cannot mutate runtime state or grant approvals.

## Limits

- Local machine, Linux verified; other platforms unverified.
- Lexical retrieval can miss renamed/obfuscated concepts; inspect
  narrowed files directly when results are empty or low-confidence.
- Indexing reads files but never executes project code.
- Token counts are estimates; provider-reported usage stays in the
  runtime's own records and may be unknown (null).

