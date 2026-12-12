#!/usr/bin/env bash
# Audits the packages uv.lock pins, by hash, with pip-audit from the `audit` group.
# Usage: audit-locked-deps.sh UV_EXPORT_SCOPE...
#   --all-groups          every locked package: the runtime dependencies and the dev tools
#   --no-default-groups   the runtime dependencies only, as `pip install permit-langflow` gets them
set -euo pipefail

if [[ $# -eq 0 ]]; then
  echo "Usage: $0 UV_EXPORT_SCOPE... (--all-groups or --no-default-groups)" >&2
  exit 2
fi

requirements="$(mktemp)"
trap 'rm -f "$requirements"' EXIT

# Installs only pip-audit, before anything it audits is installed.
uv sync --locked --only-group audit
uv export --quiet --locked "$@" --format requirements-txt --no-emit-project \
  --output-file "$requirements"
# The four orjson advisories have no fixed release: 3.13.0, the latest orjson, is affected, and
# lfx requires orjson, so it cannot be left out. Remove the --ignore-vuln lines once an orjson
# release fixes them.
uv run --locked --no-sync pip-audit --strict --disable-pip --require-hashes \
  --progress-spinner off --requirement "$requirements" \
  --ignore-vuln PYSEC-2026-4403 \
  --ignore-vuln PYSEC-2026-4404 \
  --ignore-vuln PYSEC-2026-4405 \
  --ignore-vuln PYSEC-2026-4406
