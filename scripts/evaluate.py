#!/usr/bin/env python3
"""
Evaluate ETS tree search outputs.

Computes accuracy on math benchmarks by extracting answers from model-generated
trajectories, aggregating per-step PRM scores, and grading against ground truth.

Supports two evaluation strategies:
  - Best-of-N: select trajectory with highest aggregated score
  - Weighted Majority Voting: group equivalent answers and weight by score

Usage:
    # Best-of-N with last-step aggregation (Llemma model):
    python scripts/evaluate.py --path results/answers.json --agg_func last --model_type llemma

    # Weighted majority voting:
    python scripts/evaluate.py --path results/answers.json --agg_func majority_vote \\
        --model_type llemma --weighted --weight_agg last

    # Save results to file:
    python scripts/evaluate.py --path results/answers.json --agg_func last \\
        --model_type llemma --output_path results/accuracy.txt
"""

import argparse
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.aggregation import get_aggregation_func
from src.evaluation import evaluate_best_of_n, evaluate_majority_vote
from src.extraction import get_extraction_func

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--path",
        type=str,
        required=True,
        help="Path to the answers.json file from ETS tree search.",
    )
    parser.add_argument(
        "--agg_func",
        type=str,
        required=True,
        choices=["min", "prod", "mean", "last", "majority_vote"],
        help="Aggregation strategy. Use 'majority_vote' for voting-based evaluation.",
    )
    parser.add_argument(
        "--model_type",
        type=str,
        required=True,
        choices=["llemma", "mistral", "gsm", "metamath"],
        help="Model type for answer extraction format.",
    )
    parser.add_argument(
        "--weighted",
        action="store_true",
        default=False,
        help="Use weighted votes in majority voting (default: unweighted).",
    )
    parser.add_argument(
        "--weight_agg",
        type=str,
        choices=["min", "prod", "mean", "last"],
        default=None,
        help="Aggregation function for vote weights (required if --weighted).",
    )
    parser.add_argument(
        "--output_path",
        type=str,
        default=None,
        help="Optional path to write results to a text file.",
    )
    args = parser.parse_args()

    # Validate arguments
    input_path = Path(args.path)
    if not input_path.exists():
        logger.error("Input file not found: %s", args.path)
        sys.exit(1)

    if args.agg_func == "majority_vote" and args.weighted and args.weight_agg is None:
        parser.error("--weight_agg is required when using --weighted with majority_vote")

    # Get functions
    extract_func = get_extraction_func(args.model_type)

    logger.info("Starting ETS answer evaluation")
    logger.info("  Input: %s", args.path)
    logger.info("  Strategy: %s", args.agg_func)
    logger.info("  Model type: %s", args.model_type)

    # Run evaluation
    if args.agg_func == "majority_vote":
        weight_func = get_aggregation_func(args.weight_agg) if args.weighted else None
        accuracy = evaluate_majority_vote(
            path=args.path,
            weighted=args.weighted,
            weight_func=weight_func,
            extract_func=extract_func,
        )
        logger.info("Majority vote accuracy: %.4f", accuracy)
    else:
        agg_func = get_aggregation_func(args.agg_func)
        accuracy = evaluate_best_of_n(
            path=args.path,
            agg_func=agg_func,
            extract_func=extract_func,
        )
        logger.info("Best-of-N accuracy (agg=%s): %.4f", args.agg_func, accuracy)

    # Write results
    if args.output_path:
        output_path = Path(args.output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "a") as f:
            f.write(
                f"\nagg_function {args.agg_func} weighted: {args.weighted}"
                f"\n accuracy: {accuracy}\n"
            )
        logger.info("Results appended to %s", args.output_path)

    logger.info("Evaluation complete.")


if __name__ == "__main__":
    main()
