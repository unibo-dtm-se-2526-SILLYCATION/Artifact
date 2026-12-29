# GitHub Actions during step 21

## Runner selection

The [post-merge run for #51](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/actions/runs/52339777701)
lost all three macOS jobs before any steps ran. The
[run for #52](https://github.com/unibo-dtm-se-2526-SILLYCATION/Artifact/actions/runs/52363869956)
lost the Python 3.12 job in the same way. GitHub reported hosted runner
acquisition failures and capacity constraints for macOS ARM64. These jobs
provide no test results. Both runs failed and skipped deployment.

The first CI change keeps the existing push filters, pull request events
and manual CI dispatch. It switches the macOS jobs to a
[standard public Intel runner](https://docs.github.com/en/actions/reference/runners/github-hosted-runners).
The [macOS 26 Intel software list](https://github.com/actions/runner-images/blob/main/images/macos/macos-26-Readme.md)
includes all three Python lines. Actual compatibility and queue reliability
must be assessed from completed Actions jobs.

| Runner | Python versions |
| --- | --- |
| ubuntu-24.04 | 3.11, 3.12, 3.13 |
| windows-latest | 3.11, 3.12, 3.13 |
| macos-26-intel | 3.11, 3.12, 3.13 |

Preliminary Checks uses Ubuntu 24.04 and Python 3.13 with a 30-minute
timeout. It runs compilation, Ruff, Mypy, the format check and pytest with
coverage, then uploads the HTML report. All nine matrix jobs depend on
these checks. Each has 45 minutes and runs the test suite. Fail-fast is
disabled so a failed combination leaves the others running.

Each environment installs Poetry from `requirements.txt` and verifies
version 2.2.1 before installing the project with
`POETRY_INSTALLER_RE_RESOLVE=false`. CI uses read-only repository contents,
disables checkout credential persistence and receives no publication secrets.

## Publication pause

In this revision, `check.yml` ends after the test matrix. It has no deploy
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

## Follow-up

macOS ARM64 is outside the ordinary matrix in this phase. The earlier
emulated Linux ARM64 Docker startup check covers a different platform.
PR 2 will address extended compatibility, repeated runs and coverage policy.
PR 3 will address automated Docker smoke tests. See [Docker](docker.md)
for the current local backend checks.
