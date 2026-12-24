# CI/CD pack

Standard: no single standard; built on pipeline stages (verify, build once, deploy by promotion), protected environments, least privilege for pipeline credentials, and supply-chain basics (pinned dependencies and actions, lockfiles). Look up the CI platform's current docs (Context7 or the official site) before writing its configuration.

## When it applies

The project has, or needs, CI configuration (`.github/workflows/`, `.gitlab-ci.yml`, `azure-pipelines.yml`, `bitbucket-pipelines.yml`, a `Jenkinsfile`, a mobile build service), a deploy step, environments, or secrets used by a pipeline. A local-only prototype with no remote is `none`; no CI at all in a project with users is a P1 gap.

## Light: self-check while building

1. CI runs the profile's own `test`, `lint` and `typecheck` commands on every pull request and on main, so green in CI means the same as `wp check` locally.
2. Secrets live only in the CI platform's secret store or a secret manager: never in workflow files, the repository, build output or logs (no `echo` of a secret, no debug dump of the environment).
3. Every third-party action, orb or container image is pinned to an exact version: a full commit SHA for actions, a digest or exact tag for images. No `@main`, `@master` or `:latest`.
4. A failed step fails the pipeline: no `|| true`, `continue-on-error` or ignored exit codes on test, lint, build or deploy steps.
5. Deploying to production runs only from main or a tag, through a protected environment with a manual approval or an equivalent gate. A deploy run from Claude's own shell is red zone: the hook asks.

## Full: pick the environments and the gates

Decide as Directional decisions with `wp decide` (Foundational when a paid CI plan, a new cloud account or production access is involved):

- **Environments:** which exist (dev, preview per pull request, staging, production), what deploys where, and who approves.
- **Promotion:** the same build artifact moves from staging to production; production never rebuilds from source.
- **Required checks:** which jobs must pass before merge, set as branch protection on the host (the user sets it; tell them where).
- **Credentials:** short-lived tokens via OIDC to the cloud where the platform supports it; default token permissions read-only.
- **Supply chain:** lockfile committed and used (`npm ci`, `--frozen-lockfile`, `--locked`), dependency review on pull requests, automated update pull requests.

Example "Scope / level" cell: `GitHub Actions · PR: test lint typecheck build · staging auto, prod manual approval · OIDC to cloud · actions SHA-pinned`.

## The lens review (`lens:ci-cd`)

Read the changed pipeline files and any script they call. One row per finding, with file:line:

1. Triggers: does untrusted code (a fork pull request) run with secrets or a write token? (`pull_request_target` checking out the fork's code is the classic case.)
2. Each item of the light checklist: pass, fail, or n/a with why.
3. Untrusted input (branch names, pull request titles, issue text) interpolated straight into a shell line.
4. Deploy jobs: the environment, its protection, the artifact they deploy, and a rollback path.
5. Required checks still match the job names after a rename (a renamed job can silently stop being required).

BLOCK on any secret exposure, an unpinned third-party action with secrets in reach, or an unprotected production deploy. Changes the user must make in the host's settings are `not verifiable` with the exact steps.

## Sections (`ref/`)

| File | Read it when the work has |
|---|---|
| `pipeline.md` | a new or changed pipeline, stages, required checks, caching, a slow or failing CI run |
| `environments-and-secrets.md` | environments, deploy jobs, approvals, secrets, tokens, cloud credentials |
| `supply-chain.md` | third-party actions or images, lockfiles, dependency updates, build provenance |
