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
- FORGE ships least-privilege defaults (no wildcard allow, env files denied,
  push/sudo/destructive commands denied, external directories ask), but the
  operating system and the user remain the final authority.
- Never run FORGE with elevated privileges or on machines containing data
  you would not want an agent to read.
