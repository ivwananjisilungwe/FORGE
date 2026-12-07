---
name: API Contracts
description: Define, change and verify API contracts — request/response shapes, errors, versioning, auth, pagination, idempotency and compatibility. Use when adding an endpoint, changing a payload, wiring a client to a server, or resolving a contract mismatch.
---

# API Contracts

## Procedure

1. **Write the contract before the code.** Method, path, auth requirement,
   parameters (name, type, required, default, constraints), request body,
   response body, status codes, error envelope.
2. **Be explicit about absence.** Nullable vs optional vs missing; empty array vs
   null; default values applied server-side or client-side.
3. **Define errors once.** A single envelope (`{error: {code, message, details}}`
   or the project's existing shape), a stable code list, and which HTTP status
   maps to which condition. Never leak stack traces or internal identifiers.
4. **Version deliberately.** Additive changes (new optional field) are safe;
   removing, renaming, retyping or changing semantics is breaking. Breaking
   changes need a version bump, a deprecation window or a coordinated release.
5. **Pagination, filtering, sorting.** Choose one convention and apply it
   everywhere: cursor vs offset, page size limits, sort field whitelist.
6. **Idempotency.** For creates and payments, accept an idempotency key and
   document retry semantics. For PUT/PATCH, state full-replace vs partial.
7. **Verify both sides.** Run a real request against the real handler; compare
   the actual payload to the documented one. Check the client's expectations.
8. **Record the contract** where the team will find it: OpenAPI, types, schema
   file, or the endpoint's doc comment.

## Contract template

```
METHOD /path
Auth:      <scheme + required scope/role>
Params:    <name: type (required|optional, default) — constraint>
Body:      <shape>
200:       <shape + example>
4xx/5xx:   <condition → code → message>
Notes:     <idempotency, rate limit, pagination, caching, deprecation>
```

## Compatibility checklist

- [ ] No removed or renamed fields on a live contract
- [ ] New fields optional with safe defaults
- [ ] Enum additions tolerated by clients (unknown-value handling)
- [ ] Error codes unchanged for existing conditions
- [ ] Auth requirements unchanged or migrated with notice
- [ ] Timestamps, units, currency and timezone stated
- [ ] Both client and server updated and tested together

## Constraints

- Never change a public contract silently.
- Never document an endpoint you have not called or read end to end.
- Do not invent status codes; use the project's existing conventions.
