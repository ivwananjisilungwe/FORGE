# FORGE distribution

Portable, provider-independent distributable package. Install it with
`tools/forge-install install` (see docs/install.md), or stage and
validate it in isolation with:

- tools/forge-stage --dry-run --dest <temporary-config-dir>
- tools/forge-stage --dest <temporary-config-dir>
- tools/forge-validate <temporary-config-dir>
- tools/forge-doctor

## Layout

- agents/forge.md - sanitized primary agent (least-privilege profile)
- agents/specialists/ - 15 domain specialists (subagents, recursion denied)
- agents/workers/ - 2 generic workers (read-only explorer, bounded implementer)
- skills/ - 13 original FORGE skills (see docs/skills-provenance.md)
- commands/ - /workflow plus the /forge-* codebase-intelligence commands
  (forge-map, forge-refresh, forge-health, forge-impact, forge-trace,
  forge-architecture, forge-intelligence, forge-diff, forge-cache,
  forge-doctor), each delegating to forge-arch
- opencode.json.example - provider-independent template: no API keys, no
  provider/model pins, no account identifiers. Users keep their own
  existing OpenCode provider configuration and simply add the agents;
  inference cost and availability depend on the user's selected provider.
  Optional per-agent model overrides are supported by OpenCode agent
  frontmatter (model:) - the distributable agents intentionally omit it.

## Permission posture

No agent ships wildcard allow. Profiles: primary (shell ask-by-default,
git read commands allowed, push/sudo/rm-rf denied, env files denied,
external directories ask), implementation specialists (subagent denied),
read-only roles (architect, security, reviewer, explorer: edit and shell
denied except git read commands), release (push/publish denied).
Pattern rules are runtime-enforced when matched, but they are not a
sandbox: scripts, interpreters, and composed commands can evade patterns.
See docs/permissions.md.
