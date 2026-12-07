# Troubleshooting

## The forge agent does not appear

- Confirm the files are in the right directory: agents/*.md under the same
  OpenCode config directory OpenCode actually reads (global
  ~/.config/opencode or project .opencode).
- Run tools/forge-doctor to see detected config/data directories.
- With the bundled CLI you can verify discovery without a model:
  opencode-cli --standalone debug agents

## Permission prompts block a command

FORGE ships shell ask-by-default and denies push/sudo/destructive patterns.
Approve the specific command in the OpenCode UI, or adjust the permission
rules in the agent file deliberately. Do not remove deny rules for
destructive or privileged commands.

## A command was denied that I expected to run

Rules are ordered and the last match wins. Read the resolved permission
list (debug agents) before editing; keep the most specific rule last.

## The installer refuses to update

A file was modified after installation. Either keep your edit (update skips
it) or run update --force to back up and replace it.

## Rollback did not restore something

Rollback restores the newest backup set. Check forge-install status and
.forge/backups/ in your config directory.

## Legacy CLI errors (database schema)

If you have both a legacy 1.x CLI and a V2 installation, use the V2 CLI for
agent/session operations. forge-doctor warns when it detects the mismatch.

## Still stuck

Open an issue with: FORGE version, OpenCode version, OS, the exact command,
and the actual error output. Never paste credentials or private file
contents.
