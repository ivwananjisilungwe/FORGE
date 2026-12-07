# Security Policy

FORGE is an AI engineering agent framework. Security reports are welcome.

## Reporting a vulnerability

Open a private security advisory on the GitHub repository (Security tab ->
Report a vulnerability) or contact the maintainers listed in the repository
profile. Do not open a public issue for an exploitable problem.

Include: affected component/version, impact, reproduction steps, and the
smallest suggested fix if known. Never include real credentials or private
data in a report.

## Supported versions

Only the latest alpha release receives fixes during the alpha period.

## Security model (what FORGE does and does not guarantee)

- Agent permission rules are enforced by OpenCode when a rule matches
  (allow / deny / ask). They are pattern-based and are NOT a sandbox:
  scripts, interpreters, and composed commands can evade simple patterns.
- forge-authz is an ADVISORY classifier, not a security boundary.
- Runtime-managed approval (P03-S01 correction): approval-required
  actions are denied by default; the optional tty mode requires an
  interactive operator typing a per-request digest-bound confirmation
  on the coordinator's terminal. File-based approvals from 0.2.0 are
  ignored. Any local process running as the operator user can still
  misuse the interactive terminal itself - run the coordinator only in
  terminals you control, and prefer direct native sessions for actions
  that truly need approval.
- FORGE ships least-privilege defaults (no wildcard allow, env files denied,
  push/sudo/destructive commands denied, external directories ask), but the
  operating system and the user remain the final authority.
- Never run FORGE with elevated privileges or on machines containing data
  you would not want an agent to read.
## Managed execution profiles (P10)

- offline-readonly: no model dispatch, no untrusted-code execution,
  read-only operations only.
- trusted-local: everyday coding on your own project. Explicitly NOT
  isolated: native OpenCode permissions and your operator policy are the
  boundary. Do not use it for untrusted code you would not run yourself.
- restricted: managed execution inside a verified OS boundary
  (bubblewrap or systemd-run --user scope). Fail-closed: if the boundary
  is unavailable the profile is refused; it is never silently downgraded.

Profiles are strict-schema validated (tools/forge-policy) and enforced at
dispatch by forge-runtime/forge-bench (unsupported profiles are typed
blocked before any spawn; approval_mode defaults to deny).

## P10 hardening (summary)

- ACP frames: bounded buffer/frame, malformed/oversized frames fail
  closed, authenticate errors typed, stderr not inherited, process-group
  cleanup (no orphaned children).
- Installer: digest-verified manifest (tamper -> refuse before writes),
  hardlink/symlink escape refusals, byte-exact rollback.
- Packaging/CI: archive member verification (no absolute/traversal/
  duplicate/symlink/device/oversize members), COMPONENTS.json
  (stdlib-only, zero third-party runtime deps), deterministic local
  secret scan in CI (hard findings gate), least-privilege workflow
  permissions (contents: read).
- Diagnostics: opt-in bounded bundle; secrets, home paths, control
  characters and bidi overrides redacted across exported surfaces.

## Residual risks and honest limits

- Same-UID processes are not a sandbox; hashes prove consistency, not
  authentication; native pattern permissions are not a sandbox.
- TTY approval requires a genuine operator at the coordinator terminal;
  it is not cryptographic authentication.
- FORGE does not promise prompt-injection immunity or complete local
  adversarial isolation. Live security evidence remains quota-gated;
  offline fixture evidence is never presented as live proof.
