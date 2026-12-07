---
name: Repository Discovery
description: Map an unfamiliar repository before changing it — stack, entry points, conventions, test commands, ownership boundaries, and the exact files a task touches. Use when starting work in an unknown codebase, when the user asks where something lives, or before planning any change.
---

# Repository Discovery

Use this before editing an unfamiliar repository, and whenever a task requires
locating code rather than changing it.

## Procedure

1. **Instruction files first.** Read `AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`,
   `README.md` and any `.opencode/` or `.cursor/` rules. They override your
   defaults.
2. **Manifests and lockfiles.** Identify the stack and versions:
   `package.json`, `pyproject.toml`, `go.mod`, `Cargo.toml`, `pubspec.yaml`,
   `build.gradle(.kts)`, `pom.xml`, `*.csproj`, `composer.json`, `Gemfile`.
3. **Layout.** One line per top-level directory: what lives there, what must not
   be touched (generated, vendored, build output).
4. **Entry points.** Application bootstrap, route registration, CLI entry,
   background workers, scheduled jobs.
5. **Commands.** Find the real build/test/lint/typecheck commands — from the
   manifest scripts, Makefile, justfile or CI workflow. Note which actually work.
6. **Conventions.** Naming, layering, error style, dependency injection, test
   placement, fixture patterns, migration tooling.
7. **Locate the target.** Use `glob` for names, `grep` for symbols and strings.
   Read only the relevant ranges. For each hit, note `file:line` and purpose.
8. **Impact.** Find callers/importers of anything you will change. Note public
   surfaces: exported symbols, routes, schemas, config keys.

## Output

```
Stack:      language/framework/runtime versions that matter
Layout:     path → purpose (relevant subset only)
Commands:   build / test / lint / typecheck (verified or unverified)
Targets:    file:line → what it does
Conventions: constraints the change must respect
Impact:     callers, public surfaces, generated code
Unknowns:   what you could not determine and why
```

## Constraints

- Verify paths before claiming they exist. Never guess a filename.
- Do not read entire large files — search first, then read ranges.
- Do not modify anything during discovery.
- Separate observed facts from inferences.
- If the repo is a monorepo, identify the package boundary before going deeper.
