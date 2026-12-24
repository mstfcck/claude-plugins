# Supply chain: what the pipeline pulls in

Everything the pipeline downloads runs with the pipeline's rights: actions, orbs, images, packages, install scripts. The aim is that each one is the exact thing someone checked, and that a change to it shows up as a reviewed diff.

## Pinning

| Item | Pin to | Not |
|---|---|---|
| Third-party CI actions, orbs, templates | the full commit SHA, with the version in a comment | a branch (`@main`) or a movable tag (`@v4`): the owner, or an attacker who takes over the account, can change what it points to |
| Actions owned by the platform vendor | SHA is safest; an exact version tag is the minimum | a branch |
| Container images (runners, services, base images) | a digest (`@sha256:…`) or at least an exact version tag | `:latest` |
| Language and tool versions | a version file in the repository (`.nvmrc`, `.python-version`, `.tool-versions`, `global.json`, toolchain files) | "whatever the runner has" |
| Dependencies | the committed lockfile | ranges resolved fresh on every run |

Pins go stale. Pair pinning with automated update pull requests (Dependabot, Renovate or the host's equivalent) that bump SHAs and versions and run the full verify stage. Look up the current configuration format for the tool chosen.

## Lockfiles

- Applications commit their lockfile. CI installs with the command that fails when the lockfile and the manifest disagree (`npm ci`, `pnpm install --frozen-lockfile`, `yarn install --immutable`, `pip install --require-hashes` or `uv sync --locked`, `poetry install` with a checked lock, `cargo build --locked`, `go mod verify`). Check the exact flag for the project's tool version.
- A pull request that changes the lockfile without a manifest change, or changes many transitive packages for a small upgrade, gets a closer look.
- One package manager per project: two lockfiles (for example `package-lock.json` and `yarn.lock`) means nobody knows which one is real.

## Dependency review

- On pull requests that change dependencies: a dependency review or audit step that fails on known critical or high advisories (`npm audit`, `pip-audit`, `cargo audit`, `govulncheck`, `osv-scanner`, or the host's dependency review). Decide the threshold with the user; a failing threshold nobody fixes gets disabled, so start where the project is clean.
- New dependencies are a Directional decision in the build playbook: maintained, licence fits (licensing pack), checked in the registry. The pipeline does not replace that check.
- Install scripts run code at install time. Where the ecosystem allows it, disable them in CI for packages that do not need them, and treat a new package with an install script as a review point.
- Typosquatting: a new dependency whose name is one letter from a popular one is checked by hand.

## Secret scanning

- Run a secret scanner on pull requests (the host's built-in push protection or secret scanning where available, or a scanner such as gitleaks or trufflehog). Look up the current options.
- The Wolfpack hook blocks known key formats from being written into files during the session; CI scanning catches what came from elsewhere (other contributors, older history).

## Provenance and signing (when it matters)

For libraries others install, container images others run, or regulated products:

- Publish from CI only, never from a laptop, so every release has a build log.
- Generate build provenance or attestations and sign artifacts where the registry supports it (SLSA levels, Sigstore). Look up the registry's current support.
- Publishing credentials are scoped to the one package and live in a protected environment; prefer the registry's trusted publishing (OIDC) over long-lived tokens where offered.

For an application only its owner deploys, pinning, lockfiles, dependency review and secret scanning are enough; say so rather than adding signing by habit.

## Pitfalls

- `curl … | sh` in a pipeline: an unpinned, unreviewed script with the pipeline's rights. Download a pinned version and check its checksum, or use a pinned action.
- Caches written by pull request jobs and read by main or release jobs can carry poisoned content. Keep release builds free of caches that untrusted jobs write.
- Docker base images age: rebuild on a schedule so security fixes in the base arrive, and scan the image.
- A pinned SHA from a fork of the action instead of the original repository. Check the SHA belongs to the repository you meant.
