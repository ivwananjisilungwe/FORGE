# ADR 0004: FORGE verify engine (P06)

Status: accepted for 0.4.0-alpha.1 (pending live qualification).

Decision: a stdlib-only CLI, tools/forge-verify, that turns claims into
revision-bound evidence. Plans are data; execution authority comes only
from an operator-owned check policy (templates with exact argv heads).
Repository content, plans, and worker output are untrusted: argv-form
execution against an allowlist, no shell, minimal environment, bounded
output with redaction. Executing repository tests still runs repository
code - templates for that require explicit operator policy or owned
fixture scope; argv filtering is not a sandbox and is never claimed as one.

Evidence bundles are content-addressed by construction: each record
binds plan digest, policy fingerprint, source snapshot (HEAD + dirty
digest), check and attempt ids, digests, exit codes, and redaction
status. Freshness is revalidated at consumption; stale evidence is
STALE, never PASS. Gate evaluation maps requirements to checks with
declared evidence-kind requirements (fixture/offline/live/remote/
operator); a fixture cannot satisfy a live requirement.

Alternatives rejected: trusting agent summaries (P03 J03 failure mode),
test-framework-specific parsers for every ecosystem (bounded unittest
text parsing + exit codes only, counts null otherwise), external CI-as-
verification (branch CI is one evidence kind, evaluated exactly).

Compatibility: additive optional task.verify in runtime plans; legacy
plans unchanged. State lives in XDG forge-verify by opaque project id;
uninstall never deletes it; prune is explicit and owned-scope only.

