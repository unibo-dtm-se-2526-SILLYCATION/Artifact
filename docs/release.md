# Sillycation versioning and releases

## Current status

Sillycation has no official releases yet. Publication is [suspended](ci.md#publication-pause).
The [changelog](../CHANGELOG.md) covers Sillycation only. The tooling can analyze commits and render Markdown notes in memory.
Ordinary CI runs the isolated test suite. Candidate preparation is manual to trigger. Publication remains suspended.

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

A standalone `revert` does not warrant a release by itself. Supply commits
newest first so the official filter can discard a recognized revert and its
matching original in the same interval. For a rollback affecting a shipped
version, describe the actual correction with `fix` or mark an incompatibility.
An unpaired `revert!` follows the breaking rule. No dependency scope has a
special bump. Use lowercase types as shown above.

## Analysis tooling

The private [npm manifest](../package.json) pins Node.js 26.15.1 and npm
11.21.3. The former template preset required Node 24.11, assigned patches to
documentation and used unprefixed tags. The modular engine avoids bringing
in the CLI's default publication plugins and their dependency trees.

The [configuration](../release.config.mjs) restricts releases to `master`
and uses one inline plugin with the official modules:

- `@semantic-release/core` 1.0.0 resolves configuration and plugin hooks.
- `@semantic-release/commit-analyzer` 14.0.0 selects the highest applicable
  increment. The first catch-all rule disables implicit defaults (including
  automatic revert patches). Positive rules then select patch, minor or major.
  The breaking rule uses the previous release, since static rules alone cannot
  distinguish development from stable versions. The stock analyzer normally
  treats breaking changes as major in both phases.
- `@semantic-release/release-notes-generator` 15.0.1 renders sections including
  features, fixes, performance, breaking changes and non-functional work.
  Keep PR numbers in squash subjects so they remain linked in the notes.
- Both hooks use `conventional-changelog-conventionalcommits` 9.1.0 for
  consistent parsing of scopes, breaking markers and footers.

### Safe local checks

From the repository root, use the pinned toolchain. On the Intel Mac used for
validation, the official archive was checked against Node's SHA-256 manifest
and unpacked under `~/Developer/.tools`. This subshell keeps PATH changes local.

```sh
(
  set -e
  export PATH="$HOME/Developer/.tools/node-v26.15.1-darwin-x64/bin:$PATH"
  export RELEASE_PYTHON="$HOME/Developer/.tools/poetry-2.2.1/bin/python"
  npm ci --ignore-scripts --engine-strict --strict-peer-deps
  npm ls --all
  npm audit
  node --check release.config.mjs
  npm run test:release
)
```

These checks need no release credentials. For targeted checks, use the named
`resolveConfig` export with `buildPlugins: true`, then supply synthetic commits
to the analysis and notes hooks. The global `dryRun` option is enabled and
`verifyConditions` rejects attempts to disable it. No prepare or publish hook
is configured. Never invoke the full engine here, even in dry-run mode:
it can contact the remote and check push access. Avoid `npx`, which could
fetch an unpinned CLI. The paused deploy workflow still contains legacy
commands and must be replaced before enabling publication.

### First release and stabilization

Core normally chooses `1.0.0` for the first qualifying release. The analyzer
therefore stops when no previous release exists. It also rejects mismatched
tags and unsupported version formats. Only stable-format numeric triples
(including 0.x.y) are handled at this stage.

The bootstrap path prepares the initial candidate separately. Confirm there is
no prior release, read the approved `0.1.0` from Poetry and select
`0f88edc7628be7a7f18b6b29ca571357a89fec2e..HEAD` on the reviewed history.
That excludes both the template snapshot and its initialization. Pass the
exclusive lower bound as `lastRelease.gitHead` without a version, the selected
commits and the proposed version and tag to the notes hook directly.
The hook checks the boundary but does not collect Git history. Review the
notes and changelog in a PR. Only after approval and full CI may the future
publisher tag the integrated commit and publish the real first release.
Never seed the history with a fabricated tag.

Subsequent analysis uses the last reachable release tag and its version.
Use core's normal increment calculation for those releases. Promotion to
`1.0.0` needs a separately approved candidate following the same review and
CI process. Once published, its tag activates stable breaking-change rules.

### Reviewing a candidate

Use a full checkout at the repository root with the canonical HTTPS origin,
current local master and all published tags. Set `RELEASE_PYTHON` to the
absolute path of the Python 3.13 interpreter containing Poetry 2.2.1.
[The planner](../tooling/release/review.mjs) defaults to preview. It reads
local Git and anonymous public GitHub API snapshots. It needs no token.
Missing access, rate limits, mismatched master, divergent first-parent
history, unmatched tags and public releases, prereleases and competing
release branches or PRs block preparation. Check private drafts separately
as anonymous requests cannot see them. Reserve the `release/` namespace.

Future bootstrap example, **only after authorization**:

```sh
npm run release:preview -- --bootstrap
# Copy the full base SHA from the JSON and review the proposed notes.
base='<reviewed master SHA>'
git switch -c release/v0.1.0 "$base"
npm run release:prepare -- --bootstrap --base="$base" --candidate=0.1.0
git diff
npm run release:verify -- --bootstrap --base="$base" --candidate=0.1.0
```

For ordinary releases omit `--bootstrap` everywhere and substitute the
proposed version. No qualifying change means an empty preview and no
writes. For separately approved stabilization replace the flag with
`--promote=1.0.0` throughout. Humans must assess MVP readiness.

Preview requires clean master and leaves no persistent files. The ordinary
path runs core only against a disposable file-backed bare remote. The
existing notes hook renders the selected interval with GitHub links.
Preparation stages nothing. Poetry edits a scratch copy and the planner
allows only the exact version substitution. Bootstrap keeps that file
unchanged. The initial changelog must match its approved digest. Later
changelogs must match the latest published tag with headings in descending
order. Keep Unreleased empty. New notes replace the initial placeholder
or precede the existing history. The comparison ends at the reviewed SHA.
“Prepared from” records provenance. Publication dates belong to the future
publisher. Review breaking changes, links and generated text manually.

The JSON supplies branch, base, version, title and PR body. Use the title
`chore(release): prepare vX.Y.Z` for one signed commit and the PR to master.
Verify again from that clean commit before integration. Verification accepts
the matching remote branch and open PR at that SHA. Check their ownership,
base and description manually. An identical unstaged preparation is a no-op.
Other changes, including staged edits, block verification. Remote checks
cannot lock master. If it advances, stop and regenerate from the new base
after resolving any old candidate. Avoid concurrent local writers. Require
all ordinary CI jobs, including distribution verification, and human review.
No command commits, pushes, opens a PR, creates a tag or publishes.

## Release tests

Run `npm run test:release` after the clean installation above. The command
uses the built-in Node test runner and local dependencies. It exits with
a failure if any check fails. CI runs the same command in the independent
[Release Tooling Checks job](ci.md#ordinary-validation) on Ubuntu 24.04.
The local runner targets Linux and macOS with Git on the system PATH
(`/usr/bin:/bin`). It needs no production credentials.

- [Policy tests](../tooling/release/policy.test.mjs) exercise the real hooks
  for both release phases. They cover increment priority, scopes, both
  breaking footers, excluded types, malformed messages and revert pairs.
  They check the allowed hooks, invalid dry-run settings and inconsistent
  tags. Synthetic notes use a fictitious GitHub URL for link formatting
  only. The first notes test supplies an explicit interval. It does not
  discover the history or create a release.
- [Engine tests](../tooling/release/engine.test.mjs) use the public core
  resolver and full engine with the project configuration in dry-run mode.
  Only the repository URL is supplied by the fixture. The engine computes
  the versions. A fix, feature and breaking change from 0.1.0 yield 0.1.1,
  0.2.0 and 0.2.0 respectively. From 1.0.0 they yield 1.0.1, 1.1.0 and
  2.0.0. Mixed commits choose the largest increment. Documentation alone,
  neutralized changes, standalone reverts and development branches produce
  no release. With no valid tag (including a lone malformed tag), ordinary
  analysis must stop before selecting a first version.
- [The launcher](../tooling/release/run.mjs) starts a separate process in
  a fresh temporary home with a minimal environment, no personal Git
  configuration or SSH agent, and only Git file transport enabled. Each
  scenario creates its own repository and bare clone. The resolved URL
  must match that clone before the engine runs. No real remote is used.

Git may fetch from the local clone, update internal fetch bookkeeping and
probe write permission with `git push --dry-run`. The tests inspect Git
Trace2 for these probes and compare HEAD, branch, status, tracked bytes,
tags, local configuration and both sets of refs before and after each run.
Core 1.0.0 returns the proposal in its `releases` array even with no
publication plugin. This is potential release data only. Temporary fixtures
are removed in finally blocks, including after errors. A negative test
exercises cleanup explicitly.

Run `npm run test:review` for the [candidate scenarios](../tooling/release/review.test.mjs)
alone. Synthetic second commits stand in for the reviewed boundary. Mocked
public snapshots allow stale-master and conflicting PR tests without hosted
access. Tests also cover rollback, repeatability and inspection of a patch
wheel and sdist. For the extended local check use
`REVIEW_INSTALL=1 npm run test:review`. This explicitly enables the existing
distribution check with pip dependency resolution, isolated installs and
loopback smoke tests. Hosted publication is outside these simulations.

## Python distribution checks

Run from a clean Git checkout on Linux or macOS with Python 3.13 and
Poetry 2.2.1. Use the Python interpreter containing Poetry and its
bundled Poetry Core for these commands. For example, with a fresh
temporary tooling environment:

```sh
work=$(mktemp -d)
python3.13 -m venv "$work/tools"
"$work/tools/bin/python" -m pip install -r requirements.txt
"$work/tools/bin/poetry" check --lock
"$work/tools/bin/python" scripts/distribution_cases.py
"$work/tools/bin/python" scripts/check_distribution.py "$work/packages"
(cd "$work/packages" && shasum -a 256 -c SHA256SUMS)
```

Choose a new output directory. The checker removes its temporary builds,
two runtime environments and SQLite databases on exit. Keep the three output
files as needed and dispose of the separate tooling environment afterwards.
For a build alone, use `poetry build` (defaults to `dist/`).

* Poetry builds one pure Python wheel (`py3-none-any`) and one source
  distribution (`.tar.gz`). Python constraints still apply. The wheel
  includes the license, embedded README and distribution metadata. The
  sdist includes README, LICENSE, pyproject.toml and PKG-INFO. Both must
  contain the tracked Python modules and the three UI assets byte for byte.
  There are no console scripts. Launchers use `python -m`.
* The check compares name, version, summary, author, license, Python range
  and runtime dependencies against project metadata. Poetry Core 2.2.1
  serializes the first author entry only. One collective Author field
  preserves the three names in order without shipping contact addresses.
  The Apache-2.0 identifier preserves the existing Apache license.
* Only expected regular files are accepted before extracting the sdist.
  Paths outside the manifest, duplicate names, links, altered sources and
  invalid wheel RECORD hashes fail the check. A heuristic scan flags common
  private keys, tokens, credentials, email addresses and local paths. It
  cannot establish the absence of all secrets or personal data. Inspect
  sources before committing. Never add generated archives to Git.
* The extracted sdist builds a second wheel through Poetry. All unpacked
  wheel members must match. Whole-wheel byte equality is reported separately:
  archive timestamps or compression can differ. This is a functional
  round trip, not a guarantee of byte reproducibility across machines.
* Each wheel gets a fresh virtual environment outside the checkout.
  Ordinary pip resolution needs index access and selects compatible runtime
  versions from wheel metadata. It does not read poetry.lock. In contrast,
  Docker installs the locked main group before installing its wheel without
  dependency resolution. Neither archive freezes the entire dependency tree.
* Each isolated interpreter runs pip check and verifies imports from
  site-packages, installed version and non-editable origin. On loopback,
  the probe checks OpenAPI, anonymous rejection, registration, login, trip
  creation, authenticated dashboard and persistence after an API restart.
  It starts `python -m sillycation` in external API mode against that server
  on a dedicated port, fetches the sign-in page, compares CSS and SVG bytes,
  and authenticates with the installed UI client. This avoids reserving
  port 8000 in CI. It does not replace manual desktop/mobile acceptance.

[CI retention](ci.md#python-distribution-checks) is temporary. Verification
and storage create neither a GitHub Release nor a package registry upload.
Both publication paths remain suspended.

## Planned release process

1. Prepare the version, changelog and release notes from actual changes in a
   reviewable pull request. Automation must never commit directly to master.
2. After integration, require all ordinary CI jobs to pass on the same master
   commit, including release tooling, the test matrix and Docker smoke test. A failed, cancelled
   or skipped required job blocks publication.
3. Tag that verified commit and publish the wheel, source distribution (sdist)
   and SHA-256 checksums with the notes on GitHub Releases.

Publishing a Docker image to GitHub Container Registry (GHCR) remains under
evaluation. PyPI publication is not authorized.
