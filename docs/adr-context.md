# ADR 0002: FORGE context engine (P04)

Status: accepted for 0.3.0-alpha.1.

Context: P03 runtime executes plans but workers and the primary still
discover relevant code by ad-hoc search, repeatedly spending tokens and
turns on environment/repo discovery (observed in P03 journeys). P04 adds
bounded, offline, explainable repository intelligence without a daemon,
database, embeddings, or provider calls.

Decision: a stdlib-only CLI, tools/forge-context, plus additive optional
task.context binding in the P03 plan schema (schema_version stays 1;
legacy plans without context run unchanged).

- Discovery: git ls-files -z (tracked; untracked opt-in) or bounded walk
  for non-Git roots. No writes during discovery; git subprocesses are
  read-only argv form with timeouts and capped output.
- Policy before indexing: name-based exclusions (secrets, env files
  except sanitized *.example/*.sample/*.template subject to content
  scan, keys, DBs, backups), generated/vendor/cache dirs, binary and
  oversized files, symlinks (never followed), nested repos. Tracked
  does not imply safe: eligible text is content-scanned for credential
  patterns; hits are excluded with a reason count (never the value).
- Index: metadata + lexical postings only (no content copies). Chunks
  are line ranges with digests; snippets are retrieved on demand from
  revalidated source. Python symbols/imports via ast; other languages
  via labelled regex heuristics. Deterministic scoring with reasons.
- Packs: versioned JSON, byte/token/file caps enforced after
  serialization, excerpts delimited as untrusted data with provenance
  (path, lines, digest, freshness). A pack is not authorization.
- Memory: per-project/per-task structured entries with provenance and
  confidence, capped and prunable; never transcripts or secrets;
  cannot mutate runtime state or grant approvals (P03-S01).
- State: XDG state dir keyed by opaque project id (hash of canonical
  root); atomic writes, flock during refresh, schema/policy checks on
  load, explicit invalidate/clear scoped to owned state only.

Alternatives rejected: embedding/vector service (provider cost and
offline violation), full-repo dumps to the model (token waste),
daemon indexer (lifecycle/attack surface), storing snippet caches
(stale-secret risk outweighs minor speed gain; retrieval re-reads are
bounded and cheap for <=200-line chunks).

Compatibility: additive plan field; installer adds one binary and
ships docs/examples under forge/; uninstall never touches context
state (explicit purge only). Platforms: verified Linux; other OSes
unverified.

