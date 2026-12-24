# Architecture pack

Standard: no single standard; built on module boundaries, explicit interfaces, one-way data flow and recorded decisions. The C4 model (context, containers, components) is an optional notation for the map; ISO/IEC 25010 quality characteristics (maintainability, reliability, performance efficiency, security, portability, …) are the vocabulary for trade-offs.

## When it applies

Almost always at `light`: any change to code. Raise it to `full` when there are several modules or services, more than one data store or client, a team or agent working in parallel, a greenfield stack to choose, or a brownfield codebase whose structure is unclear. A single-file script or a static page stays `light`.

## Light: self-check while building

1. The change stays inside its module, or reaches another module only through that module's public interface (its exported functions, API or events), never its internals or tables.
2. No new dependency direction that closes a cycle (A imports B and B now imports A, directly or through C); shared code moved down to a common module instead.
3. A new library, service or data store is a recorded decision: `wp decide --class directional` for a library that is easy to swap, `foundational` (the user picks) for a data store, hosting, auth provider or anything paid or hard to reverse.
4. Configuration and secrets come from the environment or a secret store, with a documented default for local runs; no URLs, keys or limits hard-coded per environment.
5. The simplest design that meets this slice: no interface with one implementation, no plug-in point, layer or generic "engine" that no current acceptance criterion needs.

## Full: a map, recorded decisions, a chosen stack

1. **Architecture map**, in the profile or a file it links (`.wolfpack/architecture.md`, at most one screen): each module with its one-line responsibility, the modules it may depend on, the data it owns, the data stores, and the external services with their paid plan. A small C4 container diagram is optional; the table is required. See `ref/boundaries.md`.
2. **Decisions** carry context, options with cost, choice, consequences and reversibility. Foundational ones go to the user in plain words first. See `ref/decisions.md`.
3. **Greenfield stack**: constraints from the brief, then 2–3 candidates, then a criteria table, versions checked with Context7. See `ref/stack-choice.md`.
4. **Splitting**: split a module only for a reason in `ref/boundaries.md` (different change rate, owner, scaling or data); never in advance.

Profile row "Scope / level": what the map covers and where it lives, for example `map in .wolfpack/architecture.md · 4 modules (web, api, worker, shared) · Postgres + S3 · deps: web→api→shared, worker→shared`.

## The lens review (`lens:architecture`)

1. Read the map and the diff. For each changed file: which module owns it, and does every new import or call follow an allowed dependency?
2. One row per finding: rule (boundary, cycle, undecided dependency, config, over- or under-engineering), file:line, the concrete consequence (what breaks or becomes hard, for whom), the fix.
3. Check the decisions: every new library, store or service in the diff has a decision (`wp decide list`); a Foundational one has the user's words.
4. Fit: name the larger design rejected as over-engineering and the smaller one rejected as under-engineering, each with the requirement that decides it.
5. If the change makes the map wrong, updating the map is part of the slice: a stale map is a finding.

Rules: no consequence, no finding ("not clean" is not a finding). Style taste is not architecture. A deliberate shortcut that names its limit in a decision is not a finding until the real load crosses that limit.

## Sections (`ref/`)

| File | Read it when the work has |
|---|---|
| `boundaries.md` | a new module or folder, a call across modules, a cycle, a shared model, a split or merge |
| `decisions.md` | a new library, data store, service, hosting or auth choice; a choice to explain to the user |
| `stack-choice.md` | a greenfield project, a new platform or client, a rewrite or a migration to another stack |
