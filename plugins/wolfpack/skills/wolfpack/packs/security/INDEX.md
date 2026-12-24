# Security pack

Standard: OWASP ASVS 5.0.0 (345 requirements in 17 chapters, levels 1–3). The tables in `ref/` are the criteria, one file per chapter (`asvs-06-…` is chapter V6); a review starts from them, not from memory. Protecting stored data is here (V14); whether the product may hold personal data at all is the privacy pack.

## When it applies

Accounts or sign-in, user input reaching code, a network endpoint, files, secrets or keys, payments, personal data, a dependency or build change. A static page with no input and no backend is `none`.

## Light: self-check while building

1. Input that reaches SQL, a shell, a file path, a URL, a template or HTML is parameterized or encoded at that point, not only validated at the edge (V1, V2).
2. Every endpoint checks who is calling and whether they may act on this exact record, not only on records of this type (V8).
3. No secret in the code, the client bundle, logs or error messages; secrets come from the environment or a secret store (V13, V16).
4. Passwords use a slow hash (argon2id, scrypt or bcrypt); session tokens are random, expire, and die at sign-out (V6, V7, V11).
5. A new dependency is maintained and has no known critical advisory (`npm audit`, `pip-audit`, or the ecosystem's equivalent) (V15).

## Full: pick the level and the chapters

Level, asked as a Foundational decision with a recommendation:

- **L1**: no accounts and no personal data (a tool, a public catalogue).
- **L2**: accounts or personal data. The default for most products.
- **L3**: a failure moves money or harms health or safety at scale.

Chapters: mark each of the 17 as applying or not, with evidence a stranger can check ("V17: no WebRTC in the dependencies"). Record the result in the profile row, for example `ASVS 5.0 L2 · V1 V2 V3 V4 V6 V7 V8 V13 V14 V16`. Re-check when the brief changes platforms, accounts, tenancy or data.

## The lens review (`lens:security`)

1. Read the chapters that the profile row lists **and** that the change touches, each in full. If the row lists none, pick from the diff the chapters it touches, at most four, and name the ones you skipped. Never read all seventeen.
2. For every requirement at or below the level, one row: ID, result, evidence.
   - `pass`: you saw the code, test or configuration that meets it (file:line).
   - `fail`: not met. It is a finding by itself; cite the ID and the fix.
   - `n/a`: the thing it is about does not exist here. A whole section may share a row.
   - `not verifiable`: needs a running environment, device or account. Give the user the steps.
3. Then think as an attacker beyond the list: another user's or tenant's data, abuse of the business logic (negative quantities, replayed discounts, skipped steps), secrets in the diff.
4. Run the project's scanners if it has them (secret scan, dependency audit, static analysis); record command and result.

Rules: no evidence, no pass ("looks fine" is `not verifiable`); a finding outside the list needs the concrete attack (who, with which request, gets what); never lower the level to pass a review, only the user accepts a risk, recorded with `decide`. This is a code and configuration review, not a penetration test; say so when the risk calls for one.

## Sections (`ref/`)

| File | Read it when the work has |
|---|---|
| `asvs-01-encoding-and-sanitization.md` | input reaching HTML, SQL, a shell, a URL, a template, a parser or a deserializer |
| `asvs-02-validation-and-business-logic.md` | any input; a multi-step flow; limits, quotas or money |
| `asvs-03-web-frontend-security.md` | a browser front end: cookies, CSP, CORS, headers |
| `asvs-04-api-and-web-service.md` | an HTTP API, GraphQL or WebSocket |
| `asvs-05-file-handling.md` | file upload, download, storage or processing |
| `asvs-06-authentication.md` | sign-in, passwords, MFA, recovery, an identity provider |
| `asvs-07-session-management.md` | sessions, session tokens, sign-out, re-authentication |
| `asvs-08-authorization.md` | roles, permissions, tenants, another user's data |
| `asvs-09-self-contained-tokens.md` | JWT or another signed token |
| `asvs-10-oauth-and-oidc.md` | OAuth or OpenID Connect, as client, resource server or provider |
| `asvs-11-cryptography.md` | encryption, hashing, random values, keys |
| `asvs-12-secure-communication.md` | TLS, calls between services or to outside services |
| `asvs-13-configuration.md` | secrets, build and deploy configuration, backend components |
| `asvs-14-data-protection.md` | personal or sensitive data: storage, caching, logs, retention |
| `asvs-15-secure-coding-and-architecture.md` | dependencies, memory-unsafe code, concurrency, mass assignment |
| `asvs-16-security-logging-and-error-handling.md` | security events, audit logs, error messages |
| `asvs-17-webrtc.md` | WebRTC |
