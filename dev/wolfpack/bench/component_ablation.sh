#!/usr/bin/env bash
# Component ablation: the plugin with and without one component, on the same cases.
# Usage: dev/wolfpack/bench/component_ablation.sh <path inside plugins/wolfpack to remove> [claude plugin eval args...]
#   dev/wolfpack/bench/component_ablation.sh skills/wolfpack/packs --case a11y-lens --runs 3
# Runs the full plugin, then a temp copy without the component, both single-arm. Costs real money.
set -euo pipefail
cd "$(dirname "$0")/../../.."
python3 dev/wolfpack/bench/build_scaffolds.py --check
component="$1"; shift
[ -e "plugins/wolfpack/$component" ] || { echo "no such component: plugins/wolfpack/$component" >&2; exit 2; }
copy="$(mktemp -d)/wolfpack"
trap 'rm -rf "$(dirname "$copy")"' EXIT
rsync -a --exclude 'evals/results' plugins/wolfpack/ "$copy/"
rm -rf "${copy:?}/$component"
run() {
  claude plugin eval "$1" --ablation none --scaffold --trust-plugin --allow-tools Bash Edit Write --no-publish "${@:2}"
}
echo "== with $component"
run plugins/wolfpack "$@" || true
echo "== without $component"
run "$copy" "$@" || true
