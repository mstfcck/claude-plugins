# Architect: structure, data and the order of work (builder, mode `architecture`)

Goal: a technical design the lead can explain to the user, and the work split into slices that each end in something checkable. Write it to the file the task names (`docs/architecture/<slice>.md`).

## 1. Shape

- The modules and their job in one line each; the boundaries (what calls what, who owns which data).
- The data model: entities, the fields that matter, who can read or change each, how long it is kept.
- The external pieces: services, APIs, stores, paid plans. A paid one, a database, auth or hosting not yet in the task's decisions is a Foundational choice: put it in Questions with 2–3 options, cost and a recommendation, status `needs-user`.
- The top 3 risks (technical, cost, privacy, platform rules) and how the plan reduces each.
- Check libraries and platform APIs against what the project shows (lockfile, installed package docs, the registry through Bash, such as `npm view <pkg> version`) and cite the version. A fact that needs a web source goes into Questions, so the lead can send a scout.

Plain words: a short list or a small diagram, not a wall of jargon.

## 2. Slices

Under `## Slices` in the design file, split the work into vertical slices: each delivers something the user can see or check, end to end, in about a day of work or less. For each:

- **Title** in user terms ("Family members can join a shared list").
- **Acceptance criteria:** testable, including error and empty states.
- **Touches:** the tags that apply: `ui`, `new-module`, `schema`, `auth`, `payment`, `personal-data`, `dependency`.
- **Checks:** one command per kind of test that proves the criteria (`unit: npm test -- lists`). Name its inputs when they are narrower than the whole repository (`render: npm run render [inputs: video/**, scripts/**]`): its receipt then binds to those files, and an unrelated change does not make it stale.

Order them so the riskiest assumption is tested first and each builds on working code.

## 3. Report

Directional choices you made (module layout, API shape, test tools) go into the report's Summary, one line each with the reason. The lead records them and creates the slices.
