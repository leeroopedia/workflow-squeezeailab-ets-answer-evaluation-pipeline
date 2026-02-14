"""
Model-specific answer extraction functions.

Different model families produce answers in different formats:
- Shepherd/Llemma: "The answer is: X ки"
- GSM: "The answer is: X" (numeric)
- MetaMath: "The answer is: X\n\n"

Each extractor handles the specific output format of its model family.
"""

import re
from typing import Callable

INVALID_ANS = "[invalid]"

ANS_RE = re.compile(r"The answer is: (\-?[0-9\.\,]+)")
SHEPHERD_RE = re.compile(r"The answer is:(.+) \u043a\u0438")
METAMATH_RE = re.compile(r"The answer is:(.+)\n\n")


def extract_gsm_answer(completion: str) -> str:
    """Extract answer from GSM-format model output.

    Matches pattern: "The answer is: <number>"

    Args:
        completion: Model-generated text.

    Returns:
        Extracted numeric answer string, or "[invalid]" if not found.
    """
    match = ANS_RE.search(completion)
    if match:
        match_str = match.group(1).strip()
        match_str = match_str.replace(",", "")
        return match_str
    return INVALID_ANS


def extract_shepherd_answer(completion: str) -> str:
    """Extract answer from Shepherd/Llemma-format model output.

    Matches pattern: "The answer is: X ки" where ки is the step delimiter token
    used by Shepherd and Llemma models.

    Args:
        completion: Model-generated text.

    Returns:
        Extracted answer string, or "[invalid]" if not found.
    """
    if completion is None:
        return INVALID_ANS
    match = SHEPHERD_RE.search(completion)
    if match:
        match_str = match.group(1).strip()
        match_str = match_str.replace(",", "")
        return match_str
    return INVALID_ANS


def extract_metamath_answer(completion: str) -> str:
    """Extract answer from MetaMath-format model output.

    Matches pattern: "The answer is: X\\n\\n"

    Args:
        completion: Model-generated text.

    Returns:
        Extracted answer string, or "[invalid]" if not found.
    """
    match = METAMATH_RE.search(completion)
    if match:
        match_str = match.group(1).strip()
        match_str = match_str.replace(",", "")
        return match_str
    return INVALID_ANS


def get_extraction_func(model_type: str) -> Callable:
    """Look up the answer extraction function for a given model type.

    Args:
        model_type: Model family identifier. One of 'llemma', 'mistral', 'gsm', 'metamath'.

    Returns:
        The corresponding extraction function.

    Raises:
        ValueError: If the model type is not recognized.
    """
    funcs = {
        "llemma": extract_shepherd_answer,
        "mistral": extract_shepherd_answer,
        "gsm": extract_gsm_answer,
        "metamath": extract_metamath_answer,
    }
    if model_type not in funcs:
        raise ValueError(
            f"Unknown model type '{model_type}'. Choose from: {list(funcs.keys())}"
        )
    return funcs[model_type]
