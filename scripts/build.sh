#!/usr/bin/env bash
# Writes one archive for each package to dist/, once the engine accepts it and
# its tests pass, and SHA256SUMS. Usage: scripts/build.sh [VERSION]
#
# VERSION, of a release, must be the version of every package. The tool `mcs` is
# downloaded once and held to its checksum, or built from MCS_REVISION where
# `tools.env` names one, or named by MCS; the engine's program `axioval` is taken
# from the PATH, or named by AXIOVAL. A release needs released tools.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
export PATH="$HOME/.local/bin:$PATH"
source scripts/tools.env

if [[ -n "${1:-}" && -n "${MCS_REVISION:-}${ENGINE_REVISION:-}" ]]; then
  echo "scripts/tools.env names unreleased tools; a release needs released ones" >&2
  exit 1
fi
axioval="${AXIOVAL:-axioval}"
mkdir -p .tools
if [[ -n "${MCS:-}" ]]; then
  mcs="$MCS"
elif [[ -n "${MCS_REVISION:-}" ]]; then
  mcs=".tools/$MCS_REVISION/mcs.pyz"
  if [[ ! -f "$mcs" ]]; then
    source="$(mktemp -d)"
    trap 'rm -rf "$source"' EXIT
    git -C "$source" init --quiet
    git -C "$source" fetch --quiet --depth 1 https://github.com/axioval/mcs "$MCS_REVISION"
    git -C "$source" checkout --quiet FETCH_HEAD
    "$source/scripts/release.sh" ".tools/$MCS_REVISION" >/dev/null
  fi
  # Its Pkl package is no more published than the tool. Pkl looks in its cache
  # before it asks the web, and holds what it finds to the lock file.
  for metadata in ".tools/$MCS_REVISION"/axioval.mcs@*; do
    name="$(basename "$metadata")"
    case "$name" in *.zip | *.sha256) continue ;; esac
    cached="$HOME/.pkl/cache/package-2/axioval.github.io/mcs/$name"
    mkdir -p "$cached"
    cp -f "$metadata" "$cached/$name.json"
    cp -f "$metadata.zip" "$cached/$name.zip"
  done
else
  mcs=".tools/mcs-$MCS_VERSION.pyz"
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
python3 scripts/models/fall_protection.py --check
python3 scripts/models/roles.py --check
for ruleset in tests/composites/*/ruleset.json; do
  subject="$(dirname "$ruleset")"
  "$axioval" test "$ruleset" \
    --definitions packages/templates/definitions.json \
    --definitions "$subject/definitions.json"
done

rm -rf dist
mkdir dist
# What the rulebooks use and the mappings state comes first.
for name in templates vocabulary; do
  python3 "$mcs" pack "packages/$name" "dist/$name-$version.mcs" >/dev/null
done
shared=(--definitions "dist/templates-$version.mcs" --definitions "dist/vocabulary-$version.mcs")
mappings=()
for folder in packages/mapping-*/; do
  name="$(basename "$folder")"
  python3 "$mcs" pack "packages/$name" "dist/$name-$version.mcs" >/dev/null
  mappings+=(--definitions "dist/$name-$version.mcs")
done

# Each mapping recognises the same small building.
for ruleset in tests/roles/*/ruleset.json; do
  "$axioval" test "$ruleset" "${shared[@]}" "${mappings[@]}"
done

for manifest in packages/*/axioval.json; do
  name="$(basename "$(dirname "$manifest")")"
  [[ -f "dist/$name-$version.mcs" ]] && continue
  python3 "$mcs" pack "packages/$name" "dist/$name-$version.mcs" \
    "${shared[@]}" "${mappings[@]}" >/dev/null
  # A rulebook names roles and properties, never a word of a format.
  "$axioval" validate --neutral --ruleset "dist/$name-$version.mcs" "${shared[@]}"
  echo "$name: compiled, tests passed"
done
(cd dist && sha256sum ./*.mcs | sed 's# \./# #' > SHA256SUMS && cat SHA256SUMS)
