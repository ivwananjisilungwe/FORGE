# Installing FORGE

## Requirements

- OpenCode (V2) with at least one configured provider/model.
- bash and python3 (3.10+) for the FORGE tools.
- No root access is required and nothing is installed globally by FORGE
  beyond the OpenCode configuration directory you choose.

## Global install

  tools/forge-install install --dry-run   # preview
  tools/forge-install install

This writes agents, skills, helper tools and an example config template
into your OpenCode configuration directory (XDG_CONFIG_HOME/opencode or
~/.config/opencode). It never modifies your opencode.json, credentials or
unrelated files.

## Project-local install

  tools/forge-install install --mode project

Installs into ./.opencode for the current project only.

## After installing

1. Keep your existing provider configuration. FORGE ships none.
2. Optionally copy opencode.json.example into your opencode.json if you do
   not have one (the installer never overwrites an existing one).
3. Select the forge agent (or set default_agent to forge).

Inference cost and availability depend entirely on the provider and model
you configure.

## Upgrading

  tools/forge-install update

update replaces only files that still match the install manifest. Files you
edited are preserved and reported as conflicts; use --force to back them up
and replace them.

## Rollback

  tools/forge-install rollback

Restores the newest backup set and removes files the same transaction
created.

## Uninstalling

  tools/forge-install uninstall

Removes only unmodified installed files. Keep backups with
--keep-backups, or remove them with the default uninstall.

## Status

  tools/forge-install status
