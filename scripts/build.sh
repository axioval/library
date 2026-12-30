#!/usr/bin/env bash
# Writes one archive for each package to dist/, once the engine accepts it and
# its tests pass, and SHA256SUMS. Usage: scripts/build.sh [VERSION]
#
# VERSION, of a release, must be the version of every package. The tool `mcs` is
# downloaded once and held to its checksum, or named by MCS; the engine's program
# `axioval` is taken from the PATH, or named by AXIOVAL.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
export PATH="$HOME/.local/bin:$PATH"
source scripts/tools.env

mkdir -p .tools
mcs="${MCS:-.tools/mcs-$MCS_VERSION.pyz}"
if [[ -z "${MCS:-}" ]]; then
  if [[ ! -f "$mcs" ]]; then
    curl --fail --location --silent --show-error --output "$mcs.new" \
      "https://github.com/axioval/mcs/releases/download/v$MCS_VERSION/mcs.pyz"
    mv "$mcs.new" "$mcs"
  fi
  echo "$MCS_SHA256  $mcs" | sha256sum --check --quiet
fi

# The template library is what the pinned specification lists.
version="$(sed -n 's/^version = "\(.*\)"$/\1/p' packages/Common.pkl)"
if [[ -n "${1:-}" && "$1" != "$version" ]]; then
  echo "the packages have version $version, not $1" >&2
  exit 1
fi
python3 - "$mcs" > .tools/checks.json <<'PYTHON'
import sys, zipfile
sys.stdout.buffer.write(zipfile.ZipFile(sys.argv[1]).read("contract-data/checks.json"))
PYTHON
python3 scripts/templates.py .tools/checks.json "$version" --check

# Each composite finds what it should and nothing else.
python3 scripts/composites/build.py --check
for ruleset in tests/composites/*/ruleset.json; do
  subject="$(dirname "$ruleset")"
  "${AXIOVAL:-axioval}" test "$ruleset" \
    --definitions packages/templates/definitions.json \
    --definitions "$subject/definitions.json"
done

rm -rf dist
mkdir dist
python3 "$mcs" pack packages/templates "dist/templates-$version.mcs" >/dev/null
for manifest in packages/*/axioval.json; do
  name="$(basename "$(dirname "$manifest")")"
  if [[ "$name" != templates ]]; then
    python3 "$mcs" pack "packages/$name" "dist/$name-$version.mcs" \
      --definitions "dist/templates-$version.mcs" >/dev/null
    echo "$name: compiled, tests passed"
  fi
done
(cd dist && sha256sum ./*.mcs | sed 's# \./# #' > SHA256SUMS && cat SHA256SUMS)
