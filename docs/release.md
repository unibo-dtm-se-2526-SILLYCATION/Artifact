# Sillycation versioning and releases

## Current status

Sillycation has no official releases yet. Publication is [suspended](ci.md#publication-pause).
The [changelog](../CHANGELOG.md) covers Sillycation only. The team has agreed on
the following policy. Automated version selection and publishing still need to
be implemented and tested.

## Application version and HTTP contract

The version in `[tool.poetry]` in [pyproject.toml](../pyproject.toml) is the
source of truth. Poetry installs it as distribution metadata. Each call to
`create_app()` reads `importlib.metadata.version("sillycation")` and passes it
to FastAPI. Clients can read the result in `info.version` at `/openapi.json`.

Run `poetry install` from the project root for development. Repeat it after
changing the declared version so the installed metadata stays current.
The Docker build installs the wheel and the runtime needs no source manifest.
If the distribution metadata is missing, application creation raises
`PackageNotFoundError`. Install the project or rebuild the image before retrying.
This prevents a stale fallback version from hiding an incomplete installation.

The `/api/v1` prefix identifies the HTTP contract. Changing the application
version leaves that prefix unchanged. A new HTTP contract requires a separate
compatibility and migration decision.

## Milestones

We follow [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html).
The declared version, `0.1.0`, is the planned first release of the distributable
backend. We will use `0.x.y` during development. Frontend integration could
justify `0.2.0` if it is the next feature milestone. The team must explicitly
approve `1.0.0` once the integrated MVP and its public interfaces are stable.

We plan at least two meaningful releases before submission. Each must reflect
real project changes. Never fabricate versions or tags to meet that target.
Use tags of the form `v${version}` (for example, `v0.1.0`) and keep the
numeric version in package metadata. Published versions are immutable.

## Commit and increment rules

Follow [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/).
Write `type(scope): description` with an optional scope naming the affected
area, for example `fix(api): reject invalid dates`. Mark an incompatibility
with `!` before the colon or a `BREAKING CHANGE:` (also `BREAKING-CHANGE:`)
footer separated from the body by a blank line. Explain what breaks and how
clients can migrate. For a squash merge, check the final subject and body on
master preserve the type, relevant scope and any breaking markers from the PR.

| Change since the previous release | During 0.x | From 1.0.0 onward |
| --- | --- | --- |
| Breaking change of any type or scope | Minor, highlight incompatibility in notes | Major |
| Compatible feature (`feat`) | Minor | Minor |
| Compatible correction or performance improvement (`fix`, `perf`) | Patch | Patch |
| Ordinary `docs`, `test`, `ci`, `build`, `refactor`, `chore` | No independent bump | No independent bump |

Breaking markers take precedence over the commit type. Apply the largest
required increment once across the changes. Reset lower components to zero.
If nothing warrants a release, keep the current version and publish nothing.

These are team decisions. With no previous tag, semantic-release normally
starts at `1.0.0` for a qualifying release. Its default analyzer treats
breaking changes as major even during initial development. The inherited
preset also assigns a patch to ordinary documentation changes and uses
unprefixed tags. The first release and subsequent automation must account
for these differences before publishing is enabled.

## Planned release process

1. Prepare the version, changelog and release notes from actual changes in a
   reviewable pull request. Automation must never commit directly to master.
2. After integration, require all ordinary CI jobs to pass on the same master
   commit, including the test matrix and Docker smoke test. A failed, cancelled
   or skipped required job blocks publication.
3. Tag that verified commit and publish the wheel, source distribution (sdist)
   and SHA-256 checksums with the notes on GitHub Releases.

Publishing a Docker image to GitHub Container Registry (GHCR) remains under
evaluation. PyPI publication is not authorized.
