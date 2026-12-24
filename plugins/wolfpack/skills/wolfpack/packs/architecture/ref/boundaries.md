# Module boundaries and data flow

A boundary is useful when it lets one part change without the others noticing. Judge every boundary by that test, not by how the folders look.

## The architecture map

One table, kept current. A slice that changes the structure updates it.

| Module | Responsibility (one line) | May depend on | Owns data | External services |
|---|---|---|---|---|
| web | screens and client state | api (HTTP only) | none | analytics |
| api | business rules, authorization | shared, db | users, orders | payments provider |
| worker | emails, exports, scheduled jobs | shared, db | job queue | email provider |
| shared | types, validation, pure helpers | nothing | none | none |

Add one line for each data store (engine, what lives there, backups) and each external service (what it is used for, paid plan, what happens when it is down).

C4, if a picture helps the user: level 1 (the product, its users, outside systems) and level 2 (deployable containers and stores) are enough for most products. Skip levels 3–4; the table and the code cover them.

## What a module's interface is

- The functions, types, endpoints or events that other modules are allowed to use. Everything else is internal.
- Make it visible in the code: an `index` file or package export, an API schema, an event list. Other modules import only from there.
- An interface takes and returns plain data (IDs, value objects, DTOs), not ORM entities, open connections or UI objects.
- Data a module owns is read and written only by that module. Another module asks through the interface; it never queries the tables directly.

## Dependency direction

- Dependencies point one way: UI → application/business → domain/shared. Infrastructure (database, HTTP clients, file system) is reached through the module that owns it.
- A cycle (A → B → A, directly or through others) means the modules cannot change or be tested apart. Fix it by moving the shared part down into a module both use, or by inverting one call into an event or a callback.
- Check: most stacks have a tool that lists or forbids import cycles (a linter rule, a dependency graph tool). Look it up for the stack; use it in the lens review when the project has one.

## Data flow criteria

- One source of truth per piece of data. A copy (cache, denormalized column, client state) names its source and how it is refreshed or invalidated.
- Writes go through one path that enforces the rules (validation, authorization, invariants). Two write paths for the same data drift apart.
- Side effects that can fail independently (email, payment, third-party call) are not hidden inside a database transaction. Use an outbox, a queue or an explicit retry, and decide what the user sees on failure.
- Long or heavy work (exports, image processing, bulk email) runs outside the request, with a status the user can see.
- Every call to an outside service has a timeout and a defined behaviour when it fails or is slow.

## When to split a module (and when not)

Split when at least one is true and you can name it:

| Reason | Sign in the code or brief |
|---|---|
| Different rate of change | one part changes every slice, the rest rarely |
| Different owner or audience | an admin area, a public API, a partner integration |
| Different scaling or runtime | background jobs, heavy CPU, a different platform |
| Different data and rules | billing vs content; data with stricter privacy |
| The file or module is too large to read for one change | the slice needs reading thousands of lines it does not change |

Do not split because "it might grow", to match a pattern from a bigger product, or into separate deployable services when separate modules in one deployable would do. A modular monolith is the default for a new product; a network boundary adds latency, failure modes, deployment and cost, and is a Foundational decision.

Merge when two modules always change together, call each other in both directions, or one is a thin pass-through.

## Over- and under-engineering

| Over-engineering (a finding) | Under-engineering (a finding) |
|---|---|
| an interface or factory with one implementation and no second in sight | business rules inside UI handlers or SQL strings in views |
| a generic framework for one use | the same rule copied in two places that must agree |
| microservices, queues or caches no requirement needs | no timeout or failure handling on an outside call |
| configuration options nobody sets | environment-specific values hard-coded |
| a new dependency for a few lines the platform already provides | a design that cannot meet the brief's expected users or data size |

Each finding names the requirement (or its absence) that decides it, and the sign that would change the answer, for example "a second payment provider" or "10,000 daily users".

## Brownfield

- Draw the map from what the code actually does (imports, database access, calls), not from the README.
- Mark existing violations as known debt (P1 rows in the backlog). New code must not add more; it does not have to fix the old ones in the same slice.
- Follow the codebase's existing structure and naming even when you would choose differently. Changing the structure is its own decision and its own slice.
