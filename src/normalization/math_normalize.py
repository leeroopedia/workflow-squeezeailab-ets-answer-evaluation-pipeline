"""
Hendrycks MATH-compatible answer normalization.

This module implements the standard normalization pipeline used in the
Hendrycks MATH benchmark for comparing mathematical answers. It handles:
- LaTeX command cleanup (\\frac, \\sqrt, \\left/\\right)
- Unit and symbol removal (degrees, dollars, percentages)
- Fraction normalization (a/b -> \\frac{a}{b})
- Decimal standardization (0.5 -> \\frac{1}{2})

Based on the math_equivalence logic from the Hendrycks MATH release.
"""

import re
from typing import Optional


def _fix_fracs(string: str) -> str:
    """Fix shorthand LaTeX fractions like \\frac1b -> \\frac{1}{b}."""
    substrs = string.split("\\frac")
    new_str = substrs[0]
    if len(substrs) > 1:
        substrs = substrs[1:]
        for substr in substrs:
            new_str += "\\frac"
            if substr[0] == "{":
                new_str += substr
            else:
                try:
                    assert len(substr) >= 2
                except AssertionError:
                    return string
                a = substr[0]
                b = substr[1]
                if b != "{":
                    if len(substr) > 2:
                        post_substr = substr[2:]
                        new_str += "{" + a + "}{" + b + "}" + post_substr
                    else:
                        new_str += "{" + a + "}{" + b + "}"
                else:
                    if len(substr) > 2:
                        post_substr = substr[2:]
                        new_str += "{" + a + "}" + b + post_substr
                    else:
                        new_str += "{" + a + "}" + b
    return new_str


def _fix_a_slash_b(string: str) -> str:
    """Convert simple a/b fractions to \\frac{a}{b}."""
    if len(string.split("/")) != 2:
        return string
    a = string.split("/")[0]
    b = string.split("/")[1]
    try:
        a = int(a)
        b = int(b)
        assert string == "{}/{}".format(a, b)
        new_string = "\\frac{" + str(a) + "}{" + str(b) + "}"
        return new_string
    except Exception:
        return string


def _remove_right_units(string: str) -> str:
    """Remove unit descriptions from the right side of an expression."""
    if "\\text{ " in string:
        splits = string.split("\\text{ ")
        assert len(splits) == 2
        return splits[0]
    return string


def _fix_sqrt(string: str) -> str:
    """Fix shorthand \\sqrt3 -> \\sqrt{3}."""
    if "\\sqrt" not in string:
        return string
    splits = string.split("\\sqrt")
    new_string = splits[0]
    for split in splits[1:]:
        if split[0] != "{":
            a = split[0]
            new_substr = "\\sqrt{" + a + "}" + split[1:]
        else:
            new_substr = "\\sqrt" + split
        new_string += new_substr
    return new_string


def _strip_string(string: str) -> str:
    """Apply MATH-benchmark normalization to an answer string.

    This implements the standard normalization from the Hendrycks MATH benchmark,
    handling LaTeX formatting, units, fractions, and decimal representations.

    Args:
        string: Raw answer string to normalize.

    Returns:
        Normalized answer string.
    """
    # Linebreaks
    string = string.replace("\n", "")

    # Remove inverse spaces
    string = string.replace("\\!", "")

    # Replace \\\\ with backslash
    string = string.replace("\\\\", "\\")

    # Replace tfrac and dfrac with frac
    string = string.replace("tfrac", "frac")
    string = string.replace("dfrac", "frac")

    # Remove \\left and \\right
    string = string.replace("\\left", "")
    string = string.replace("\\right", "")

    # Remove degrees
    string = string.replace("^{\\circ}", "")
    string = string.replace("^\\circ", "")

    # Remove dollar signs
    string = string.replace("\\$", "")

    # Remove units
    string = _remove_right_units(string)

    # Remove percentage
    string = string.replace("\\%", "")
    string = string.replace("\\%", "")

    # Fix decimal representations
    string = string.replace(" .", " 0.")
    string = string.replace("{.", "{0.")
    if len(string) == 0:
        return string
    if string[0] == ".":
        string = "0" + string

    # Handle simple equations like "k = 5"
    if len(string.split("=")) == 2:
        if len(string.split("=")[0]) <= 2:
            string = string.split("=")[1]

    # Fix sqrt
    string = _fix_sqrt(string)

    # Remove spaces
    string = string.replace(" ", "")

    # Fix fractions
    string = _fix_fracs(string)

    # Convert 0.5 to \\frac{1}{2}
    if string == "0.5":
        string = "\\frac{1}{2}"

    # Fix a/b notation
    string = _fix_a_slash_b(string)

    return string


def normalize_answer(answer: Optional[str]) -> Optional[str]:
    """Normalize a mathematical answer using MATH-benchmark conventions.

    This is the primary entry point for Stage 1 normalization.

    Args:
        answer: Answer string to normalize, or None.

    Returns:
        Normalized answer string, or None if input is None.
    """
    if answer is None:
        return None
    answer = answer.strip()
    try:
        # Remove enclosing \\text{}
        m = re.search("^\\\\text\\{(?P<text>.+?)\\}$", answer)
        if m is not None:
            answer = m.group("text").strip()
        return _strip_string(answer)
    except Exception:
        return answer
