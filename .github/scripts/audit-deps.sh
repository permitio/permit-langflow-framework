#!/usr/bin/env bash
# Audits a dependency tree, by hash, with pip-audit from the `audit` group.
# Usage: audit-deps.sh TREE
#   --all-groups            every package uv.lock pins: the runtime dependencies and the dev tools
#   --no-default-groups     the runtime dependencies uv.lock pins, as `pip install permit-langflow`
#                           gets them today
#   --floor PYTHON_VERSION  the runtime dependencies at the lowest versions pyproject.toml allows
#                           (--resolution lowest-direct) on that Python, resolved as a consumer's
#                           installer does: without [tool.uv.sources] or the publish-age
#                           cooldown. Dependabot never raises a floor, so only this tree sees an
#                           advisory against one; fix it by raising the floor in pyproject.toml.
set -euo pipefail

usage="Usage: $0 --all-groups | --no-default-groups | --floor PYTHON_VERSION"

requirements="$(mktemp)"
trap 'rm -f "$requirements"' EXIT

case "${1:-}" in
--all-groups | --no-default-groups)
  if [[ $# -ne 1 ]]; then
    echo "$usage" >&2
    exit 2
  fi
  # Installs only pip-audit, before anything it audits is installed.
  uv sync --locked --only-group audit
  uv export --quiet --locked "$1" --format requirements-txt --no-emit-project \
    --output-file "$requirements"
  ;;
--floor)
  if [[ $# -ne 2 ]]; then
    echo "$usage" >&2
    exit 2
  fi
  uv sync --locked --only-group audit
  uv pip compile --quiet --no-sources --exclude-newer false --resolution lowest-direct \
    --python-version "$2" --generate-hashes pyproject.toml --output-file "$requirements"
  echo "Floor tree on Python $2:"
  grep -E '^(lfx|permit|pyjwt)==' "$requirements"
  ;;
*)
  echo "$usage" >&2
  exit 2
  ;;
esac

# The four orjson advisories have no fixed release: 3.13.0, the latest orjson, is affected, and
# lfx requires orjson, so it cannot be left out. Remove the --ignore-vuln lines once an orjson
# release fixes them.
uv run --locked --no-sync pip-audit --strict --disable-pip --require-hashes \
  --progress-spinner off --requirement "$requirements" \
  --ignore-vuln PYSEC-2026-4403 \
  --ignore-vuln PYSEC-2026-4404 \
  --ignore-vuln PYSEC-2026-4405 \
  --ignore-vuln PYSEC-2026-4406
