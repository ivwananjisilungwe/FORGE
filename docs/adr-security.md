# ADR 0008: P10 security hardening, profiles and trust boundaries

Status: accepted for 0.9.0-beta.1 (offline evidence; live security
journeys remain quota-gated).

## Decision

FORGE stays an agent first. P10 adds an explicit managed-execution
security model enforced at dispatch, not merely in the prompt:

1. **Security profiles** (tools/forge-policy, stdlib-only, read-only for
   status/validate):
   - offline-readonly: no dispatch, no untrusted execution, read-only.
   - trusted-local: everyday coding on the operator's own project;
     explicitly NOT isolated; native OpenCode permissions are the boundary.
   - restricted: managed execution inside a verified OS boundary
     (bubblewrap or systemd-run --user scope or user namespace); fail
     closed (schema-valid refusal) when the boundary is unavailable.
   Profiles are strict-schema validated (unknown keys/values rejected);
   a restricted profile cannot silently downgrade (boundary=none is
   schema-invalid, never auto-downgraded to trusted-local).

2. **Enforcement points**: forge-runtime validates plan.security_profile
   at plan load; forge-bench dispatches live attempts under the same
   deny-by-default gates (operator authorisation env, decide-gate,
   approval_mode deny). Unsupported profiles are refused with typed
   status before any spawn.

3. **ACP hardening** (forge-runtime AcpAdapter): bounded read buffer and
   frame cap (32 MiB buffer / 16 MiB frame), malformed/oversize frames
   fail closed, authenticate result checked (typed auth failure),
   stderr piped (not inherited), process-group cleanup via killpg
   (start_new_session), permission pending records written 0o600 with
   control-character-stripped raw input.

4. **Installer**: manifest writes now carry a digest; tampered manifests
   fail closed (uninstall/update refuse before any write); pre-existing
   hardlinked targets (nlink>1) refused; symlinked parents refused
   (existing). Backups/rollback unchanged (byte-exact restore).

5. **Packaging/CI**: archive verification rejects absolute/traversal/
   duplicate/symlink/device/oversize members; COMPONENTS.json declares
   stdlib-only zero third-party runtime deps with archive digests in the
   external copy (member copy carries tree identity only); CI gains a
   deterministic local secret scan (hard findings gate) and archive
   verify; workflow keeps contents:read least privilege.

## Threats considered (summary)

- Hostile repository content, manifests, plans, prompts, model output,
  subprocess output, provider responses, remote payloads, package files
  and user-supplied paths are untrusted.
- Trusted: operator policy/evaluator, coordinator process, credentials/
  provider transport (as configured by the operator), and the install
  manifest when digest-verified.
- Same-UID processes can tamper with ordinary files and terminal
  interfaces; hashes detect change, not authenticate; native pattern
  permissions are not a sandbox; no immunity to prompt injection is
  claimed.

## Residual risks (explicit)

- same-UID co-tenant processes can still read/write our files unless an
  OS boundary (restricted profile) is used.
- TTY approval is not cryptographic authentication; it is bound to a
  real operator at the coordinator's terminal.
- Doctor probes run host binaries (--version); bounded timeouts apply,
  but a compromised host binary could misbehave (operator-machine
  trust assumption).
- Restricted profile relies on bwrap/systemd-run availability; when
  unavailable it fails closed and the profile is reported unsupported.

## Alternatives rejected

- A mandatory sandbox for all execution (would break everyday coding and
  the ACP live path; restricted is opt-in and fail-closed).
- A new approval channel or file-based decisions (S01 removed these;
  none re-added).
- Third-party security scanners (paid/networked; deterministic local
  checks preferred; coverage disclosed when a scanner is unavailable).

## Addendum (P11): enforcement is real, not labels

The security profile is retained in the normalized plan together with a
pinned effective-policy identity (profile, boundary, policy digest), so
plan_digest, checkpoint and resume are all bound to it; a policy change
invalidates resume (digest mismatch) instead of silently continuing.

Operator policy is the floor: forge-runtime accepts an operator-supplied
profile (--security-policy) from the trusted controller CLI. Plans and
repository content are untrusted and may only request tighter controls;
a plan that requests a weaker profile (or looser field under the same
profile) is refused before execution. Without an operator policy the
plan's own profile applies (legacy semantics, documented).

Restricted execution launches the actual worker inside a functionally
probed bubblewrap boundary: read-only base filesystem, private read-only
/home, private /tmp, no network, no inherited environment (validated
allowlist only), only the owned workspace writable. Capability support is
boundary-specific and requires an actual isolated child to succeed - a
version string is never accepted as proof. systemd-run --user scopes are
process grouping, not isolation, and are never counted as a sandbox.

Behavioral evidence (not source-text assertions): inside the boundary a
workspace write succeeds while home read/write and network access are
denied and HOME is absent. provider-only networking is refused in
restricted mode because bwrap can only deny all networking; it is never
advertised as enforced. Unsupported boundaries are refused before spawn
(no silent fallback to bare execution).
