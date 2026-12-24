#!/usr/bin/env bash
# Generates the unified SkellyPings V1+V2 dashboard assets into httpdocs/dist/data/,
# cleans copy and punctuation via tools/clean-stats.py, minifies
# skellypings_dashboard_data.json, and writes a tiny stats_summary.json for index.html.
#
# Requires read-only Firestore credentials for project freemocap-user-pings
# (via GOOGLE_APPLICATION_CREDENTIALS in CI, or local gcloud auth).
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT_DIR="${1:-$REPO_ROOT/httpdocs/dist/data}"
PROJECT_ID="${SKELLYPINGS_GCP_PROJECT:-freemocap-user-pings}"
SKELLYPINGS_REPO="${SKELLYPINGS_REPO:-https://github.com/freemocap/skellypings.git}"

TMP_DIR=""
if [ -n "${SKELLYPINGS_DIR:-}" ]; then
  WORK_DIR="$SKELLYPINGS_DIR"
else
  TMP_DIR="$(mktemp -d)"
  trap 'rm -rf "$TMP_DIR"' EXIT
  git clone --depth 1 "$SKELLYPINGS_REPO" "$TMP_DIR/skellypings"
  WORK_DIR="$TMP_DIR/skellypings"
fi

uv --directory "$WORK_DIR" sync --frozen
uv --directory "$WORK_DIR" run --no-sync dashboard.py \
  --project "$PROJECT_ID" \
  --no-embed \
  --title "FreeMoCap Usage Statistics" \
  --output-dir "$OUT_DIR"

python3 "$REPO_ROOT/tools/clean-stats.py" "$OUT_DIR"
