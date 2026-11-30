#!/usr/bin/env bash
# Reproduce every result in the repository from a clean checkout.
#
#   bash scripts/run_all.sh
#
# Expect roughly an hour on four cores. Every stage writes its table to
# results/metrics and the last one renders results/figures.

set -euo pipefail

cd "$(dirname "$0")/.."

mutantpilot download
mutantpilot overview
mutantpilot benchmark
mutantpilot ablation
mutantpilot curve
mutantpilot transfer
mutantpilot holdout
mutantpilot figures

echo
echo "Tables:  results/metrics"
echo "Figures: results/figures"
