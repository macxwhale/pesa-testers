#!/usr/bin/env bash
# Decrypts a run into runs/<id>/, then deletes the run (logs and artifacts) from GitHub.
# Usage: bash pesa/collect.sh [run id, default the latest]
set -euo pipefail
cd "$(dirname "$0")/.."
RUN=${1:-$(gh run list --workflow agent-testers.yml -L 1 --json databaseId -q '.[0].databaseId')}
bash scripts/collect.sh "$RUN"
ls runs/"$RUN"/*/results/*/report.md >/dev/null 2>&1 && gh run delete "$RUN" && echo "Run $RUN deleted from GitHub; results in runs/$RUN" || echo "No report came back: run $RUN kept on GitHub for its logs"
