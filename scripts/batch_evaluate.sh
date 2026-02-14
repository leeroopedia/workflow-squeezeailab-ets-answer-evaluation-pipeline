#!/usr/bin/env bash
# Batch evaluation script for multiple ETS search widths.
#
# Runs weighted majority voting with last-step aggregation across
# widths 16, 64, and 256. Adjust paths as needed.
#
# Usage:
#   bash scripts/batch_evaluate.sh
#
# Expects answers.json files at:
#   results/ets_{WIDTH}_math500/answers.json

set -e

for WIDTH in 16 64 256; do
    export path="results/ets_${WIDTH}_math500/"

    echo "=== Evaluating width=${WIDTH} ==="
    python3 scripts/evaluate.py \
        --path "${path}/answers.json" \
        --agg_func majority_vote \
        --output_path "${path}/results_vote_last.txt" \
        --model_type llemma \
        --weighted \
        --weight_agg last
done

echo "=== Batch evaluation complete ==="
