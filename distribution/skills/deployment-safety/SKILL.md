---
name: Deployment Safety
description: Prepare and gate releases — environment verification, build reproducibility, migration ordering, health checks, rollout and rollback. Use before deploying, releasing, publishing, or changing production configuration.
---

# Deployment Safety

## Procedure

1. **Identify the target.** Environment (dev/staging/prod), service, region,
   version, and who is affected. If the target is production, stop and get
   explicit authorisation before any mutating command.
2. **Verify readiness.**
   - build passes from a clean checkout
   - the relevant test suite passes (report counts)
   - migrations are ordered, tested, and reversible or explicitly accepted as not
   - required env vars and secrets exist in the target (names, never values)
   - config diffs reviewed — no debug flags, no localhost URLs, no widened CORS
3. **Order the rollout.** migrations → deploy → smoke → verify → traffic shift.
   Or expand/contract for schema changes. Never deploy code that requires a
   column the migration has not created yet.
4. **Define the smoke test** before deploying: the specific request or check that
   proves the new version works in the target environment.
5. **Define rollback** before deploying: previous version/artifact, how to
   revert the migration, how to restore traffic, expected data implications.
6. **Watch after deploy.** Error rate, latency, saturation, logs. State the
   observation window and the threshold that triggers rollback.
7. **Record** what was deployed, by whom, the version/commit, and the result.

## Gate checklist (all must be true before production)

- [ ] Explicit user authorisation for this environment
- [ ] Build artifact identified and reproducible
- [ ] Tests run with real results
- [ ] Migration plan reviewed; destructive steps approved separately
- [ ] Secrets present in target (names verified, values never printed)
- [ ] Rollback path written and tested or reasoned
- [ ] Smoke test defined
- [ ] Monitoring/alerting in place for the change

## Prohibited without explicit authorisation

Production deploy · release/publish to a registry or store · DNS or TLS changes ·
firewall/WAF changes · IAM or permission changes · deleting backups · paid
resource creation · changing live payment or billing behaviour.

## Constraints

- Never print or commit secret values.
- Never deploy from an uncommitted or unreviewed tree.
- Never run `terraform apply`, `kubectl apply`, `docker push`, store uploads or
  cloud mutations as a "test".
- If a gate cannot be satisfied, stop and report — do not lower the gate.
