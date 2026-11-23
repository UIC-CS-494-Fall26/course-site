#!/usr/bin/env bash
# Fetch the source for every target, each pinned to its vulnerable version.
# Source is for reading. The live warm-up app comes from Docker (see targets/).
#   bash scripts/fetch_targets.sh
set -euo pipefail
cd "$(dirname "$0")/.."
SRC=targets/src
mkdir -p "$SRC"

clone_at() {  # repo  ref  dir
  local repo="$1" ref="$2"
  local dir="$SRC/$3"
  if [ -d "$dir/.git" ]; then echo "[skip] $3 already fetched"; return; fi
  echo "[fetch] $3 at $ref"
  # A tag or branch clones shallow (small); a bare commit falls back to a full clone.
  git clone -q --depth 1 --branch "$ref" "$repo" "$dir" 2>/dev/null \
    || { git clone -q --filter=blob:none "$repo" "$dir"; git -C "$dir" checkout -q "$ref"; }
}

plugin_zip() {  # slug  version
  local slug="$1" ver="$2"
  local dir="$SRC/$slug"
  if [ -d "$dir" ]; then echo "[skip] $slug already fetched"; return; fi
  echo "[fetch] $slug $ver (WordPress plugin)"
  local zip
  zip="$(mktemp -t "$slug").zip"
  curl -sL -o "$zip" "https://downloads.wordpress.org/plugin/${slug}.${ver}.zip"
  mkdir -p "$dir"; unzip -q -o "$zip" -d "$dir"; rm -f "$zip"
}

plugin_zip wp-job-portal        2.5.4
plugin_zip filebird             6.4.2.1
plugin_zip broken-link-checker  2.4.4
# Typebot has no plugin zip. The monorepo is large, and the bug sits in apps/builder,
# so fetch only that app plus packages, blobless and sparse (tens of MB, not hundreds).
typebot_sparse() {  # tag
  local dir="$SRC/typebot"
  if [ -d "$dir" ]; then echo "[skip] typebot already fetched"; return; fi
  echo "[fetch] typebot $1 (sparse: apps/builder/src + packages, read-only snapshot)"
  git clone -q --filter=blob:none --no-checkout --depth 1 --branch "$1" \
    https://github.com/baptisteArno/typebot.io "$dir"
  git -C "$dir" sparse-checkout set apps/builder/src packages
  git -C "$dir" checkout -q
  rm -rf "$dir/.git"   # a source snapshot for reading; the fix diff lives in the key
}
typebot_sparse v3.12.0

echo
echo "Done. Source trees are under $SRC/."
echo "The live warm-up app is the toy app; one WordPress target also runs, see targets/README.md."
