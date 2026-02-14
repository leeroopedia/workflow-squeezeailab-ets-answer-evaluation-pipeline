"""
Score aggregation strategies for combining per-step PRM scores into a single
trajectory score.

Each function takes a list of per-step scores and returns a single float
representing the trajectory's overall quality.
"""

from typing import Callable, List, Optional


def agg_min(step_scores: List[Optional[float]]) -> float:
    """Return the minimum score across all steps.

    Most conservative strategy -- penalizes any weak step in the trajectory.

    Args:
        step_scores: Per-step PRM scores from tree search output.

    Returns:
        Minimum score value, or 0 if the list is empty.
    """
    if not step_scores:
        return 0.0
    min_score = 1.0
    for s in step_scores:
        if s is not None and s < min_score:
            min_score = s
    return min_score


def agg_mean(step_scores: List[Optional[float]]) -> float:
    """Return the arithmetic mean of step scores.

    Args:
        step_scores: Per-step PRM scores from tree search output.

    Returns:
        Mean score value, or 0 if the list is empty.
    """
    if not step_scores:
        return 0.0
    return sum(step_scores) / len(step_scores)


def agg_prod(step_scores: List[Optional[float]]) -> float:
    """Return the product of all step scores.

    Multiplicative aggregation that strongly penalizes low-scoring steps.

    Args:
        step_scores: Per-step PRM scores from tree search output.

    Returns:
        Product of all scores, or 0 if the list is empty.
    """
    if not step_scores:
        return 0.0
    prod = 1.0
    for score in step_scores:
        prod *= score
    return prod


def agg_last(step_scores: List[Optional[float]]) -> float:
    """Return the last step's PRM score.

    Uses only the final step score, which reflects the model's confidence
    in the completed solution. Default strategy in ETS evaluation.

    Args:
        step_scores: Per-step PRM scores from tree search output.

    Returns:
        Last score value, or 0 if the list is empty or last score is None.
    """
    if not step_scores:
        return 0.0
    if step_scores[-1] is None:
        return 0.0
    return step_scores[-1]


def get_aggregation_func(name: str) -> Callable:
    """Look up an aggregation function by name.

    Args:
        name: One of 'min', 'mean', 'prod', 'last'.

    Returns:
        The corresponding aggregation function.

    Raises:
        ValueError: If the name is not recognized.
    """
    funcs = {
        "min": agg_min,
        "mean": agg_mean,
        "prod": agg_prod,
        "last": agg_last,
    }
    if name not in funcs:
        raise ValueError(f"Unknown aggregation function '{name}'. Choose from: {list(funcs.keys())}")
    return funcs[name]
