---
name: Git Workflow
description: Inspect and manage repository state safely — status, diffs, history, branches, staging, commits, conflict resolution and recovery. Use before committing, when the tree is dirty, when resolving conflicts, or when a git operation needs to be undone.
---

# Git Workflow

## Procedure

1. **Look before you act.** `git status --short --branch`, `git diff --stat`,
   `git log --oneline -10`. Know what is staged, unstaged, untracked, and whether
   you are behind/ ahead of the remote.
2. **Never destroy uncommitted work.** Before any operation that could discard
   changes (`checkout`, `reset`, `clean`, `stash drop`, `rebase`), inspect the
   diff and stash or commit deliberately. Ask if the changes are not yours.
3. **Stage by intent.** `git add -p` or explicit paths. Do not `git add -A` in a
   tree containing unrelated edits, generated files or secrets.
4. **Write commits that explain why.**
   `type(scope): imperative summary` then a body with the reason, the trade-off,
   and anything a reviewer must know. One logical change per commit.
5. **Branch for isolation** when work is risky, long-running or parallel:
   `feat/…`, `fix/…`, `chore/…`. Never commit directly to a protected branch
   unless the user asks.
6. **Resolve conflicts by intent.** Read both sides, understand what each was
   trying to do, reconcile. Re-run the affected tests after every resolution.
   Never accept "ours" or "theirs" wholesale.
7. **Recover with reflog, not panic.** `git reflog`, `git reset --soft`, `git
   revert` (safe on shared history) before `git reset --hard`.

## High-risk operations — require explicit authorisation

| Operation | Why |
|---|---|
| `git push --force` / `--force-with-lease` | rewrites shared history |
| `git reset --hard` | discards uncommitted work |
| `git clean -fd` | deletes untracked files |
| `git rebase` on a shared branch | rewrites published commits |
| `git branch -D`, `git tag -d` on remote | removes others' references |
| `git filter-repo` / history rewrite | irreversible without a backup |
| `git stash drop` / `clear` | loses saved work |

Before any of these: state the effect, confirm the backup/branch, and ask.

## Pre-commit checklist

- [ ] Diff reviewed line by line, no debug leftovers
- [ ] No secrets, credentials, `.env` values or large binaries
- [ ] Tests/lint/typecheck run (report actual results)
- [ ] Commit message explains the why
- [ ] Nothing unrelated staged

## Constraints

- Never rewrite history that has been pushed and shared.
- Never commit on behalf of the user without being asked.
- Never `--no-verify` past hooks to silence a failure — fix the failure.
- Report the exact commands you ran and their output.
