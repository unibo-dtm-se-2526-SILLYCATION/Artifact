# GitHub Actions

## Ordinary validation

[The requirements](requirements_specification_final.md#nfr-05--continuous-integration)
call for automatic build, static analysis and tests on every push and pull
request. `check.yml` has no path or branch exclusions. Documentation, tag,
Renovate and Dependabot pushes also run Core CI and release tooling checks. Pull requests use the
default open, reopen and synchronize events.

| Event | Core CI | Additional jobs | Total jobs |
| --- | --- | --- | --- |
| Push outside master | Yes | Release tooling | 2 |
| Pull request | Yes | Release tooling + ordinary matrix + Docker + distributions | 8 |
| Push to master | Yes | Release tooling + ordinary matrix + Docker + distributions | 8 |
| Manual CI dispatch | Yes | Release tooling + ordinary matrix + Docker + distributions | 8 |
| Weekly or manual extended compatibility | No | Extended matrix | 10 |

Core CI (Preliminary Checks) uses Ubuntu 24.04 and Python 3.13 with
a 30-minute limit. After installation it runs the existing Poe compile,
static-checks (Ruff and Mypy), format-check, coverage, coverage-report
and coverage-html tasks. The ordinary matrix requires a successful Core
job. Each matrix job runs the full suite with `poetry run poe test`
and a 45-minute limit. Fail-fast is off and failures propagate.

| Standard runner | Ordinary matrix Python | Extended Python |
| --- | --- | --- |
| ubuntu-24.04 | 3.11, 3.12 | 3.11, 3.12, 3.13 |
| windows-latest | 3.13 | 3.11, 3.12, 3.13 |
| macos-26-intel | 3.13 | 3.11, 3.12, 3.13 |
| macos-26 (ARM64) | — | 3.13 |

Core already covers Ubuntu 3.13. The ordinary jobs cover the two other
Python lines on Ubuntu and compare platforms on 3.13. Windows and Intel
macOS issues specific to older Python versions may surface later.

Release Tooling Checks runs independently on every ordinary event.
It uses Ubuntu 24.04, read-only contents access, checkout without persisted
credentials, Node 26.15.1 and npm 11.21.3. The ten-minute job checks engine
versions, installs the lockfile with scripts disabled and strict engine and
peer checks, validates the configuration and runs `npm run test:release`.
The same job sets up Python 3.13 and Poetry from requirements.txt in a
temporary environment. It passes that interpreter as `RELEASE_PYTHON`.
Candidate scenarios use synthetic repositories, local bare remotes and
simulated GitHub responses. They build and inspect a candidate wheel and
sdist. Installation checks on the actual revision stay in the distribution
job. CI never prepares a real candidate. A failure fails CI. The job has
no publication credentials or deployment step.
See [release tests](release.md#release-tests) for local reproduction.

Job counts assume Core passes. A branch push with an open PR can trigger
two runs (two plus eight jobs). Extended compatibility is independent.

Only revisions of the same PR share a concurrency group. A newer run
may replace a pending revision and cancel the running one. Event names
isolate push and PR groups. Each push and manual run has its own run ID,
so even pending master checks survive later pushes.

## Extended compatibility

Open **Actions →
Extended compatibility → Run workflow**, select a ref and confirm.
The schedule targets Tuesday at 04:17 UTC on the default branch.
All ten combinations report separately. Investigate failures even though
this workflow is independent of ordinary CI. Queued, cancelled or skipped
jobs provide no compatibility evidence. Previous ARM64 acquisition
failures on [#51](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/actions/runs/52339777701)
and [#52](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/actions/runs/52363869956)
remain relevant when assessing [runner availability](https://docs.github.com/en/actions/reference/runners/github-hosted-runners).

Both workflows verify Poetry 2.2.1 from requirements.txt, disable
installer re-resolution and checkout credential persistence, and grant
only contents read access. Neither calls deploy.

## Python Distribution Checks

This independent job runs on pull requests, master pushes and manual CI
dispatches. It uses Ubuntu 24.04, Python 3.13 and Poetry 2.2.1, with a
25-minute limit, read-only contents access and no persisted checkout
credentials. It runs the negative cases, builds and installs both formats,
checks the running services and verifies SHA-256 sums. See the
[local distribution checks](release.md#python-distribution-checks).

After all these steps succeed, Actions retains the wheel, source tarball
and `SHA256SUMS` for 14 days under
`python-distributions-<sha>-<run_id>-<run_attempt>`. A PR build uses the
GitHub merge ref SHA. Download the archive from that run, unpack it into
a fresh directory and run `sha256sum -c SHA256SUMS` there (on macOS,
`shasum -a 256 -c SHA256SUMS`). Check the run and revision independently:
checksums detect damage but do not authenticate the producer. This job
has no deploy dependency, publishing credentials or release permissions.

## Coverage and artifacts

NFR-04 requires at least 70% overall coverage and non-negligible Web API
coverage. Core measures statements in `sillycation` and `tests` together
for comparison. The temporary coverage configuration discovers unexecuted
modules including namespace packages. A second 70% check on production
code alone prevents test code from inflating the result. The API report
covers `sillycation/adapters/api/*` separately without a numerical gate.
These checks do not establish acceptance coverage of every requirement.

On the initial local run, overall coverage was 99.00% (81 missed out of
8,086), application coverage was 98.79% (21 missed out of 1,742) and API
coverage was 98.25%. The previous 98.91% application figure omitted the
two unexecuted statements in `sillycation/__main__.py`.

To reproduce locally from the repository root in Bash after Poetry installation,
use a temporary configuration and the existing Poe tasks.

```bash
export COVERAGE_RCFILE="$(mktemp)"
printf '%s\n' '[run]' 'source = sillycation, tests' '[report]' 'include_namespace_packages = True' 'precision = 2' > "$COVERAGE_RCFILE"
PYTEST_ADDOPTS="-o faulthandler_timeout=120 --durations=10" poetry run poe coverage
poetry run poe coverage-report
poetry run coverage report --include='sillycation/adapters/api/*'
poetry run poe coverage-html
poetry run coverage report --include='sillycation/*' --fail-under=70
poetry run coverage report --format=total --fail-under=70
```

Download the HTML archive from the run summary under Artifacts. Its name
contains the tested SHA (the synthetic merge for PRs), run ID and attempt.
Two weeks allow review across two weekly cycles while limiting storage.
Core requires a nonempty index and fails on missing files. Upload precedes
the threshold checks so reviewers can inspect low coverage. Earlier test
or report failures can prevent upload. A successful upload alone does
not establish that the gate passed.

## Diagnosing stalls

[PR #53](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/pull/53#issuecomment-8191971465)
passed all ten PR jobs including Intel Python 3.13. The push passed nine.
Its Intel 3.13 job timed out during Test after runner assignment. Missing
logs leave both a suite stall and runner issues possible.

CI sets pytest options only for test steps. Default file progress keeps
logs compact. After 120 seconds in one test, faulthandler requests a thread
dump that can locate the active test if output is available. It does not
terminate the test. The ten slowest phases appear at completion.
Inspect SQLite writers, the unbounded pool.map in test_sql_login_attempts,
and executor shutdown. Bounded barrier and future waits do not guarantee
worker exit. No specific test has been implicated.

## Publication pause

The ordinary workflow has no deploy
call on push, pull request or manual dispatch. The separate `deploy.yml`
retains both manual and reusable entry points. Both run a notice job with
no token permissions and a fixed `publish` output of `false`. Only the
literal string `true` would enable the release job. A missing output
also leaves it skipped. A successful notice means publication is paused.

No dry-run flag or secret is needed for this policy. The dormant job retains
the release steps for review, with explicit Python 3.13 setup in place of
the obsolete setup.py lookup. This path has only been checked statically.
Step 22 must review trusted triggers, validation dependencies, permissions,
credentials and release behavior before deliberately re-enabling it.
Older workflow revisions retain their original behavior. Avoid dispatching
or rerunning those revisions during the pause.


## Docker Backend Smoke Test

On PRs, pushes to master and manual CI runs, a successful Core job
unlocks both the ordinary matrix and a parallel Ubuntu 24.04 job.
The latter runs `python3 -u scripts/docker_smoke_test.py` against the
Linux AMD64 backend. It inherits read-only contents access. Its 20-minute
limit allows ten minutes for a cold build, three bounded health waits
and time for API checks and cleanup. Failure blocks a green workflow.
Development pushes run Core and release tooling checks. Extended compatibility stays separate.

See [the smoke test procedure](docker.md#automated-backend-smoke-test)
for authentication, restart, replacement, cleanup and local reproduction.
The job uses no release credentials, uploads no Docker logs and publishes
no images. The #53 timeout remains unexplained. Native macOS Python
coverage does not establish Linux ARM64 container compatibility.
