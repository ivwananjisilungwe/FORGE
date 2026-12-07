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
