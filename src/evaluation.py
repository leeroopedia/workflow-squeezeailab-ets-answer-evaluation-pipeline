"""
Core evaluation logic: best-of-n selection and weighted majority voting.

This module implements the two main evaluation strategies for scoring
tree search outputs:

- **Best-of-N**: Select the trajectory with the highest aggregated step score
  per problem, extract and grade its answer.
- **Weighted Majority Voting**: Group trajectories by equivalent answers,
  weight each vote by its aggregated score, select the answer with the
  highest total weight.
"""

import json
import logging
from typing import Callable

from src.grading.grader import grade_answer

logger = logging.getLogger(__name__)


def evaluate_best_of_n(
    path: str,
    agg_func: Callable,
    extract_func: Callable,
) -> float:
    """Evaluate using best-of-n selection.

    For each question, selects the candidate trajectory whose aggregated
    step score is highest, extracts its answer, and grades against ground truth.

    Args:
        path: Path to the answers.json file from ETS tree search.
        agg_func: Score aggregation function (e.g., agg_last, agg_mean).
        extract_func: Answer extraction function for the model type.

    Returns:
        Accuracy as a fraction (num_correct / total).
    """
    with open(path, "r") as f:
        data = json.load(f)

    num_correct = 0
    total = len(data)

    for qapair in data:
        max_score = -999.999
        answer = None
        for cand in qapair["model_answer"]:
            score = agg_func(cand["step_scores"])
            if score > max_score:
                answer = cand["text"]
                max_score = score
        answer = extract_func(answer)
        ground_truth = qapair["ground_truth_answer"]
        if grade_answer(answer, ground_truth):
            num_correct += 1

    logger.info("Correct: %d / %d", num_correct, total)
    return num_correct / total if total > 0 else 0.0


def evaluate_majority_vote(
    path: str,
    weighted: bool,
    weight_func: Callable,
    extract_func: Callable,
) -> float:
    """Evaluate using weighted majority voting.

    For each question, groups candidate trajectories into equivalence classes
    (using grade_answer for equality testing), sums their weights, and selects
    the answer class with the highest total weight.

    Args:
        path: Path to the answers.json file from ETS tree search.
        weighted: Whether to weight votes by aggregated step scores.
        weight_func: Weight aggregation function (e.g., agg_last).
        extract_func: Answer extraction function for the model type.

    Returns:
        Accuracy as a fraction (num_correct / total).
    """
    with open(path, "r") as f:
        data = json.load(f)

    num_correct = 0
    total = len(data)

    for qapair in data:
        max_vote = 0
        max_rep = None
        equiv_classes = []
        equiv_weights = []

        for cand in qapair["model_answer"]:
            answer = extract_func(cand["text"])
            weight = 1
            if weighted:
                weight = weight_func(cand["step_scores"])

            flag = 0
            for i, rep in enumerate(equiv_classes):
                if grade_answer(answer, rep):
                    flag = 1
                    equiv_weights[i] += weight
                    if equiv_weights[i] > max_vote:
                        max_vote = equiv_weights[i]
                        max_rep = answer

            if flag:
                continue
            equiv_classes.append(answer)
            equiv_weights.append(weight)
            if weight > max_vote:
                max_vote = weight
                max_rep = answer

        if grade_answer(str(max_rep), qapair["ground_truth_answer"]):
            num_correct += 1

    logger.info("Correct: %d / %d (%.4f)", num_correct, total, num_correct / total if total > 0 else 0.0)
    return num_correct / total if total > 0 else 0.0
