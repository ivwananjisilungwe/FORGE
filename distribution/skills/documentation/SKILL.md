---
name: Documentation
description: Write and update technical documentation that is accurate and usable — READMEs, API references, guides, ADRs, release notes and handover notes. Use when documenting a feature, module, endpoint, decision or release.
---

# Documentation

## Procedure

1. **Name the reader and their job.** "A new backend dev adding an endpoint" and
   "an operator debugging a failed deploy" need different documents.
2. **Verify before writing.** Read the code, run the commands, check the flags,
   confirm the paths. Every command, default and version must be real.
3. **Lead with the task.** Start with what the reader wants to do, then the
   explanation. History and rationale come after.
4. **Use the right shape:**
   - **README** — what it is, why, quickstart, prerequisites, commands, structure,
     troubleshooting.
   - **API reference** — method, path, auth, parameters (type/required/default),
     request/response examples, errors, pagination, rate limits.
   - **Guide** — goal, prerequisites, numbered steps, expected output, common
     failures.
   - **ADR** — status, context, decision, consequences, alternatives rejected.
   - **Release notes** — breaking / added / changed / fixed / security, with
     migration steps.
   - **Handover** — current state, what works, what does not, known risks, next
     steps, where the bodies are buried.
5. **Show, don't tell.** One runnable example beats a paragraph of description.
   Include expected output so the reader can confirm success.
6. **Write for scanning.** Short sections, descriptive headings, tables for
   options, code blocks for anything literal.
7. **Keep it true.** If the code and the docs disagree, fix the doc or report the
   discrepancy — never document aspirational behaviour.

## Style

- Active voice, present tense, second person ("run", not "the user should run").
- No filler: "simply", "just", "obviously", "in order to".
- Define an acronym on first use.
- State units, timezones and currency explicitly.
- Absolute paths in examples when the reader's cwd is unknown.

## Constraints

- Never include secrets, tokens, internal hostnames or real customer data.
- Never document a command you did not run or a path you did not verify.
- Do not create a new document when an existing one should be updated.
- Do not leave placeholder sections ("TODO", "coming soon") behind.
