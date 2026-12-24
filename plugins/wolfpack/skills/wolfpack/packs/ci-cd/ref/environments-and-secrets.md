# Environments, deploys and secrets

## Environments

| Environment | Purpose | Deploys | Data |
|---|---|---|---|
| Local / dev | building | by the developer | fake or seed data |
| Preview | one per pull request, for review | automatically, torn down after merge | fake data; never production data |
| Staging | the release candidate, as close to production as cost allows | automatically from main | anonymized or synthetic; production copies only with the privacy pack's say |
| Production | users | from a tag or a manual trigger, with approval | real |

Small products often need only preview (or staging) and production. Add an environment when a real risk needs it, not by habit: each one costs money and upkeep.

## Promotion rules

- The artifact deployed to production is the one that passed staging: same image digest, same package, same build number.
- Configuration differs per environment; code does not. Environment differences live in variables, not in `if env == "prod"` branches.
- Database migrations run before the new code needs them and must work with the old code still running (the data pack covers this).
- Production deploys start only from main or a release tag. A deploy from a feature branch skips review.
- A deploy is finished when a smoke test or health check passed, not when the command exited.

## Protected environments and approvals

- Production (and staging, if it holds real data) is a protected environment on the CI host: only main or tags may deploy, and a named person approves. Availability of approval rules depends on the host and plan: look it up for the project's host.
- Environment secrets are attached to the protected environment, so jobs on other branches cannot read them.
- The approver is the user (or someone they name), never Claude. A deploy command Claude runs from its shell is red zone: the hook asks, and the user sees the target and cost first (ship playbook).

## Secrets

| Rule | Why |
|---|---|
| Secrets only in the CI secret store or a secret manager, referenced by name | the repository, its history and its forks are readable by many |
| Separate secrets per environment; production secrets only in the production environment | a leak in preview does not reach users |
| Never print a secret; avoid commands that echo the environment or enable shell tracing (`set -x`) around secrets | log masking only catches exact matches, not encoded or split values |
| Do not pass secrets as command-line arguments | they show in process lists and some logs; use environment variables or files |
| Pull requests from forks get no secrets | otherwise anyone can open a pull request that prints them |
| Rotate on a schedule and at once after a suspected leak or when someone leaves | a long-lived secret is a standing risk |
| Each secret has an owner and a note of where it is used | otherwise nobody dares to rotate it |

New secrets, API keys and paid accounts are red zone: the user creates them and enters them in the secret store. Tell them the exact name the pipeline expects and where to set it; never ask them to paste a secret into the chat.

## Pipeline credentials: least privilege

- Give the pipeline's built-in token read-only access by default, and widen it per job only where needed (on GitHub Actions, a top-level `permissions:` block with `contents: read`, then per-job additions).
- Prefer short-lived credentials over stored keys: OIDC federation from the CI platform to the cloud provider, with a trust policy limited to this repository and to main or the production environment. Look up the provider's current setup guide.
- A deploy credential can deploy, nothing more: no admin roles, no access to other projects.
- Personal access tokens of a person are not pipeline credentials: they break when the person leaves and carry all their rights.

## Untrusted triggers

| Trigger | Risk | Do |
|---|---|---|
| Pull requests from forks | untrusted code runs in CI | no secrets, read-only token (the default on most hosts; keep it) |
| A trigger that runs with the base repository's rights on pull request events (`pull_request_target`, `workflow_run` on GitHub) | untrusted code with secrets and write rights | never check out or run the pull request's code there; use it only for labels or comments |
| Text from issues, pull request titles, branch names in `run:` lines | shell injection | pass it through an environment variable and quote it; never interpolate it into the script text |
| Self-hosted runners on a public repository | a fork pull request can run code on your machine | use hosted runners for public repositories |
