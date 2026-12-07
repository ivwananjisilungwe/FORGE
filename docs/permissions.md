# FORGE Least-Privilege Permission Model (Phase 01)

## Mechanism (verified)

OpenCode V2 permissions are ordered rules {action, resource, effect} with
effect allow | deny | ask; the last matching rule wins. Actions observed
in the installed build and official V2 docs/schema: read, edit, glob,
grep, list, shell (V2 name; V1 used bash), subagent, external_directory,
todowrite, question, webfetch, and MCP tools as <server>_<tool>. Agent
files carry the same rule list in frontmatter. subagent_depth defaults
to 1, preventing subagents from launching subagents; distributable
subagents additionally deny the subagent action explicitly.

## Enforced vs advisory - stated plainly

- ENFORCED by the runtime when a rule matches: allow/deny/ask decisions
  (ask prompts the user). Our profiles rely on this for: env-file deny,
  git push deny, sudo deny, rm -rf deny, read-only edit deny, shell
  ask-by-default for implementation roles, external_directory ask.
- NOT a sandbox: shell patterns match a scanner-normalized command
  string. Scripts, interpreters (python -c, bash -c, node -e), aliasing,
  variable expansion, encoded payloads, and multi-step tool composition
  can evade pattern rules. Example residual risk: deny "sudo *" does not
  stop a script that invokes sudo internally if shell * is allowed;
  our profiles therefore keep shell * at ask (not allow) for every
  role that can run shell at all.
- Env-file coverage in every shipped profile: read/edit "*.env" deny,
  "*.env.*" deny (e.g. .env.local, .env.production), and read
  "*.env.example" allow (checked-in templates stay readable; editing them
  is denied by "*.env.*" only when the name differs - "*.env.example"
  itself matches "*.env.*" for edit and is therefore denied; that is
  intentional conservatism, use a normal filename for editable templates).
- forge-authz is ADVISORY ONLY (its output says advisory=true,
  enforced=false). It classifies action text conservatively; it is not
  a boundary and must never be described as one.
- FAIL-SAFE defaults shipped: no wildcard allow anywhere (enforced by
  tools/forge-validate in tests); release profile denies push/publish
  patterns outright; read-only roles deny edit and default-deny shell
  except git read commands; env files denied for read and edit in
  every profile.

## Profiles shipped in distribution/agents/

- primary (forge): read/edit workspace allow (env denied), shell ask
  with git-read allows, push/sudo/rm -rf deny, subagent allow,
  external_directory ask.
- implementation specialists + worker-implementer: same minus subagent
  (deny). Testing specialist uses this profile (test edits allowed;
  shell still ask-by-default).
- read-only (forge-architect, forge-security, forge-reviewer,
  worker-explorer): edit deny, shell deny except git status/diff/log/
  show, subagent deny.
- release (forge-release): edit ask, shell ask with git-read allows,
  push and *publish* deny, subagent deny.
- research is served by worker-explorer (read-only + webfetch-capable
  runtime tools) rather than a separate profile.

## What was tested

tools/forge-validate rejects wildcard allow, wildcard-action allow, and
unrestricted shell allow (tests encode the shell case). Agent discovery
and resolved permission rules were verified with the bundled V2 server in
`--standalone` mode inside a disposable HOME: FORGE rules resolve after
OpenCode's baseline rules, so deny/ask wins on match. Interactive ask/deny
prompts require a human-in-the-loop session and are not claimed as
verified. Pattern rules are not a sandbox.

## Managed execution profiles (P10)

Beyond the agent permission profiles above, FORGE now defines explicit
managed-execution security profiles enforced at dispatch
(tools/forge-policy; see docs/adr-security.md):

- offline-readonly: no model dispatch, no untrusted-code execution,
  read-only operations (readiness, inventory, project inspection).
- trusted-local: everyday coding on the operator's own project;
  explicitly NOT isolated; native permissions are the boundary.
- restricted: managed execution inside a verified OS boundary (bwrap or
  systemd-run --user); fails closed when unavailable - never silently
  downgraded to a weaker profile.

Profiles are strict-schema validated; unsupported profiles are typed
blocked before any spawn (forge-runtime plan validation, forge-bench
security-profile). forge-policy status reports which OS boundaries are
actually available on the host.
