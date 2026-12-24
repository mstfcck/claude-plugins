# Pipeline: stages, required checks, speed

## Stages

| Stage | Runs on | Holds | Fails the run when |
|---|---|---|---|
| Verify | every pull request and every push to main | install from lockfile, lint, typecheck, unit and integration tests, secret scan | any command exits non-zero |
| Build | after verify, on main and tags (on pull requests too, if the build can break on its own) | one versioned artifact: package, container image, app binary | the build fails |
| Slow checks | pull requests that touch the paths, or nightly | end-to-end, visual, accessibility scan, performance budget | a budget or test fails; nightly failures open a P1, not a silent red badge |
| Deploy staging | main, automatically | the artifact from Build, deployed, then a smoke test | the smoke test fails |
| Deploy production | a tag or a manual trigger, after approval | the same artifact, then a smoke test and the health check | the health check fails; then roll back (release pack) |

Rules that change the result:

- The commands in CI are the profile's commands, word for word. If CI needs extra flags (reporters, coverage), add them, but do not run a different test set.
- Build once, deploy many: staging and production get the same artifact. Rebuilding for production ships something that was never tested.
- Every run starts clean: no state from an earlier run except caches keyed on the lockfile.
- A check that is allowed to fail is not a check. Either fix it, make it a nightly report with an owner, or remove it.

## Required checks

- Mark the verify jobs as required for merging into main in the host's branch protection (or ruleset). The user sets this in the repository settings; give them the path and the exact job names.
- A required check that never runs (path filters, a renamed job) can block merging forever, or, on some hosts, be skipped silently. When adding path filters, keep one always-running job that sums up the others, and make that the required one.
- Require the branch to be up to date with main before merge when main moves fast and tests are reliable; otherwise use the host's merge queue if it has one.

## Speed

| Problem | Fix |
|---|---|
| Installing dependencies every run | the platform's dependency cache keyed on the lockfile hash; many setup actions do this with one option |
| One long job | split into parallel jobs (lint, typecheck, tests); shard large test suites |
| Every change runs everything | path filters for slow checks only; verify always runs |
| Superseded runs keep going | cancel in-progress runs of the same branch when a new commit arrives (on GitHub Actions: `concurrency` with cancel-in-progress); never cancel deploys mid-way |
| Mobile builds are slow and costly | build on pull requests only when native code changed; check the price per minute of macOS runners first |

Cache only what is reproducible from the lockfile. Never cache secrets, build output that goes to production, or anything a pull request from a fork can write to and main can read.

## Timeouts and logs

- Set a timeout on every job, sized to a few times its normal run. A hung job otherwise burns minutes and blocks merges.
- Upload test reports and screenshots of failed end-to-end tests as artifacts with a short retention, so failures can be read without re-running.
- Logs are public to everyone with read access to the repository, and on public repositories to anyone. Keep personal data and secrets out of them.

## Example: GitHub Actions, verify on pull requests

An example of the shape only. Look up the current versions and syntax in the GitHub Actions docs before using it, and replace each `<sha>` with the full commit SHA of a release you checked.

```yaml
name: verify
on:
  pull_request:
  push:
    branches: [main]
permissions:
  contents: read            # read-only token unless a job needs more
concurrency:
  group: verify-${{ github.ref }}
  cancel-in-progress: true
jobs:
  verify:
    runs-on: ubuntu-latest  # or a pinned image label; check the runner docs
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@<sha>        # pin by SHA, note the version in a comment
      - uses: actions/setup-node@<sha>      # the setup action for the project's language
        with:
          node-version-file: .nvmrc         # the version comes from the repository
          cache: npm
      - run: npm ci                         # installs exactly the lockfile
      - run: npm run lint                   # the profile's lint command
      - run: npm run typecheck              # the profile's typecheck command
      - run: npm test                       # the profile's test command
```

For other platforms (GitLab CI, Azure Pipelines, Bitbucket, Jenkins, a mobile build service) the same stages and rules apply; look up their syntax rather than translating this file.
