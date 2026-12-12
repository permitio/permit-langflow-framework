# Contributing

## Development

Needs [uv](https://docs.astral.sh/uv/). The dev tools, prek among them, are exact pins in the
`dev` dependency group, so `uv sync` installs the versions CI runs.

```
uv sync                      # .venv with the package and the dev tools, as uv.lock locks them
uv run prek install          # the hooks in .pre-commit-config.yaml on every commit
uv run prek run --all-files  # every hook on every file, as CI's prek job runs them
```

The hooks run ruff (lint and format), ty, typos, `uv lock --check`, gitleaks, actionlint,
zizmor, shellcheck and shfmt. The ruff, ty and typos hooks run through `uv run --locked`, so
they use the versions in `uv.lock`. Each tool on its own:

```
uv run ruff check            # lint: select = ["ALL"] minus the ignores in pyproject.toml
uv run ruff format           # format
uv run ty check              # types, warnings included (error-on-warning)
uv run typos                 # spelling
uv run pytest                # tests
uv run coverage run -m pytest && uv run coverage combine && uv run coverage report
```

Run the uv version pinned in the `dev` group (`uv==...`), so `uv.lock` comes out the same as
in CI. `uv lock` takes only releases at least 7 days old (`exclude-newer` in `[tool.uv]`).

### CI

`.github/workflows/test-lint.yml` runs on every pull request and push to `main`, and inside
the release. Its `CI` job fails unless every other job succeeded, so it is the one check to
require:

- **Locked dependency audit**: pip-audit on every package `uv.lock` pins, by hash
  (`.github/scripts/audit-deps.sh`, which holds the advisories it ignores).
- **Floor dependency audit**: the same on the runtime dependencies at the lowest versions
  `pyproject.toml` allows (`--resolution lowest-direct`), on Python 3.11.5 and 3.14: what a
  consumer who already has the floors keeps. Dependabot never raises a floor, so when this
  fails, raise the floor in `pyproject.toml`.
- **prek**: every hook on every file.
- **Tests**: the locked dependencies on Python 3.11 to 3.14, under coverage.
- **Compatibility**: the ranges in `pyproject.toml` on Python 3.11 to 3.14, once at the lowest
  versions they allow (`--resolution lowest-direct`) and once at the latest.
- **Build**: the wheel and sdist contents, and the wheel installed in a clean venv.
- **Dependency review** (pull requests only), **Secret scan** and **Workflow hardening**
  (actionlint and zizmor with its online audits).

The **Coverage report** job writes the combined line coverage to the job summary and blocks
nothing. `.github/workflows/security.yml` runs the dependency audit and a gitleaks scan of the
whole history every Monday.

## Releasing

To release version `X.Y.Z`:

1. In a pull request, run `uv version --no-sync X.Y.Z`, which changes the version in
   `pyproject.toml` and `uv.lock` and nothing else. Merge it.
2. Publish a GitHub release whose tag is `vX.Y.Z`, on that merge commit on `main`.

Publishing the release runs `.github/workflows/pypi-release.yml`. It runs on `published` only,
so saving a draft publishes nothing. The tag must be `v` followed by the version in
`pyproject.toml` at the tagged commit, optionally with a PEP 440 suffix such as `rc1` or
`.post1` that the version also has. Any other tag fails before anything is built, `X.Y.Z`
without the `v` included. PyPI accepts each version once, and a published release's tag
cannot be moved, so a release that fails on its tag or on the main check takes a new release
with a new tag. A release whose later job failed can re-run that job on the same tag.

Publish one release at a time: a second release waits for the first, but a third cancels the
waiting one.

The jobs, each of which runs only if the ones it waits for passed:

1. **Tagged commit is on main** fails unless the tagged commit is on `main`.
2. **Test and Lint** runs every job of `.github/workflows/test-lint.yml` on the tagged commit,
   the audit of every locked package included.
3. **Build the distributions** waits for both. It checks the tag, builds the sdist and the
   wheel with the uv version and checksum pinned in the workflow, with no cache, and fails if
   either ships anything but `permit_langflow` (`.github/scripts/check_dist_contents.py`, which
   `test-lint.yml` also runs on pull requests).
4. **Runtime dependency audit** runs `.github/scripts/audit-deps.sh` on the locked runtime
   dependencies and on their floors (Python 3.11.5 and 3.14), and fails on any advisory the
   script does not ignore.
5. **Publish to PyPI** uploads the two files with PyPI trusted publishing, with no token.

Three settings outside this repository's files protect the upload, because PyPI does not
check which branch or tag the job ran from, and a branch that edits the workflow could
otherwise upload:

- The `pypi` environment (Settings, Environments) deploys only from tags matching `v[0-9]*`,
  each deployment waits for zeevmoney's approval, and admins cannot bypass either rule.
- The `Release tags` ruleset (Settings, Rules) lets only admins create, move or delete tags
  matching `v[0-9]*` or `[0-9]*`.
- The trusted publisher of `permit-langflow` on pypi.org names repository
  `permitio/permit-langflow-framework`, workflow `pypi-release.yml` and environment `pypi`.
  Renaming the workflow file or the environment needs the same change on pypi.org first, or
  the next release cannot upload.
