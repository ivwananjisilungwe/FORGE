---
name: Security Review
description: Assess a codebase or change for exploitable risk — trust boundaries, authn/authz, input handling, secrets, dependencies, crypto and abuse paths — and report severity-ranked findings with concrete fixes. Use for security reviews, threat modelling and pre-release checks.
---

# Security Review

## Procedure

1. **Map the attack surface.** Entry points (HTTP, CLI, queue, file, webhook),
   trust boundaries, data stores, external services, privileged operations.
2. **Threat model briefly.** Assets, actors, boundaries, and the threats worth
   caring about (STRIDE as a checklist, not a ritual).
3. **Review the high-yield areas first:**
   - **AuthN**: token issuance, lifetime, rotation, storage, revocation, MFA
     bypass, password reset flow, session fixation.
   - **AuthZ**: object-level and tenant-level checks on *every* path; IDOR;
     role escalation; default-deny; admin surfaces.
   - **Input**: SQL/NoSQL/ORM injection, command injection, path traversal, SSRF,
     template injection, deserialisation, XXE, header injection.
   - **Output**: XSS (stored/reflected/DOM), unsafe HTML, open redirect,
     sensitive data in responses.
   - **Secrets**: hardcoded keys, `.env` committed, secrets in logs/errors/client
     bundles, CI variables, git history.
   - **Dependencies**: known-vulnerable versions, unpinned installs, typosquats,
     postinstall scripts.
   - **Crypto**: weak algorithms, static IVs, bad randomness, disabled TLS
     verification, missing cookie flags.
   - **Abuse**: rate limiting, enumeration, replay, unbounded uploads, cost abuse.
4. **Confirm before reporting.** Trace the data from source to sink. A finding
   needs a plausible exploit path, not a pattern match.
5. **Rank** by severity × exploitability × impact. Separate confirmed issues from
   hardening advice.

## Output

```
Scope:      <what was reviewed and what was not>
Threat model: <assets, actors, boundaries, key threats>
Findings:   <critical/high/medium/low/info>
  F1 [high] <title>
    Evidence:  file:line + data flow
    Impact:    <what an attacker gains>
    Fix:       <smallest correct change>
    Confidence: high/medium/low
Controls observed: <what is already done well>
Gaps:       <areas not covered and why>
```

## Constraints

- Never print secret values — cite the location and redact.
- Do not exploit beyond a safe local proof; never attack live third parties.
- Do not edit code unless the task explicitly authorises remediation; report
  instead.
- Do not inflate severity to seem thorough. Do not suppress a real finding to
  seem agreeable.
