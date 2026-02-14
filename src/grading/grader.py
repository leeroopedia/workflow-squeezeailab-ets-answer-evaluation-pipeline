"""
Answer grading with two-stage normalization and optional sympy equality checking.

Grading logic:
1. First compares MATH-normalized strings (Hendrycks MATH compatibility).
2. Then compares aggressively normalized strings (unit removal, LaTeX parsing,
   case-insensitive comparison, mixed number handling).
3. For tuple/interval answers: splits and compares element-wise.
4. For fractions: requires exact match (no simplification).

The sympy equality check is defined but currently disabled in the upstream
implementation.
"""

import re

import sympy
from pylatexenc import latex2text
from sympy.parsing import sympy_parser

from src.normalization.math_normalize import normalize_answer

# Substrings/patterns that may cause sympy to hang
BAD_SUBSTRINGS = ["^{", "^("]
BAD_REGEXES = [r"\^[0-9]+\^", r"\^[0-9][0-9]+"]
TUPLE_CHARS = "()[]"


def _sympy_parse(expr: str):
    """Parse an expression with sympy."""
    py_expr = expr.replace("^", "**")
    return sympy_parser.parse_expr(
        py_expr,
        transformations=(
            sympy_parser.standard_transformations
            + (sympy_parser.implicit_multiplication_application,)
        ),
    )


def _parse_latex(expr: str) -> str:
    """Parse LaTeX to a plain text expression that sympy can read."""
    expr = expr.replace("\\tfrac", "\\frac")
    expr = expr.replace("\\dfrac", "\\frac")
    expr = expr.replace("\\frac", " \\frac")  # Play nice with mixed numbers
    expr = latex2text.LatexNodes2Text().latex_to_text(expr)

    expr = expr.replace("\u221a", "sqrt")
    expr = expr.replace("\u03c0", "pi")
    expr = expr.replace("\u221e", "inf")
    expr = expr.replace("\u222a", "U")
    expr = expr.replace("\u00b7", "*")
    expr = expr.replace("\u00d7", "*")

    return expr.strip()


def _is_float(num: str) -> bool:
    try:
        float(num)
        return True
    except ValueError:
        return False


def _is_int(x: float) -> bool:
    try:
        return abs(x - int(round(x))) <= 1e-7
    except Exception:
        return False


def _is_frac(expr: str) -> bool:
    return bool(re.search(r"^-?[0-9]+.?/0*[1-9][0-9]*.?$", expr))


def _str_is_int(x: str) -> bool:
    try:
        x = _strip_properly_formatted_commas(x)
        x = float(x)
        return abs(x - int(round(x))) <= 1e-7
    except Exception:
        return False


def _str_to_int(x: str) -> int:
    x = x.replace(",", "")
    x = float(x)
    return int(x)


def _inject_implicit_mixed_number(step: str) -> str:
    """Make mixed numbers evaluable, e.g. '7 3/4' -> '7+3/4'."""
    p1 = re.compile("([0-9]) +([0-9])")
    step = p1.sub("\\1+\\2", step)
    return step


def _strip_properly_formatted_commas(expr: str) -> str:
    """Strip commas used as thousands separators, preserving tuple commas."""
    p1 = re.compile(r"(\d)(,)(\d\d\d)($|\D)")
    while True:
        next_expr = p1.sub("\\1\\3\\4", expr)
        if next_expr == expr:
            break
        expr = next_expr
    return next_expr


def _normalize(expr: str) -> str:
    """Aggressively normalize an answer expression (Stage 2).

    More aggressive than MATH-benchmark normalization. Handles:
    - LaTeX parsing via pylatexenc
    - Unit removal (degree, cm, meter, mile, etc.)
    - Million/billion/trillion expansion
    - Implicit mixed numbers
    - Case lowering
    - Integer rounding

    Args:
        expr: Expression string to normalize.

    Returns:
        Normalized expression string, or None if input is None.
    """
    if expr is None:
        return None

    # Remove enclosing \\text{}
    m = re.search("^\\\\text\\{(?P<text>.+?)\\}$", expr)
    if m is not None:
        expr = m.group("text")

    expr = expr.replace("\\%", "%")
    expr = expr.replace("\\$", "$")
    expr = expr.replace("$", "")
    expr = expr.replace("%", "")
    expr = expr.replace(" or ", " , ")
    expr = expr.replace(" and ", " , ")

    expr = expr.replace("million", "*10^6")
    expr = expr.replace("billion", "*10^9")
    expr = expr.replace("trillion", "*10^12")

    for unit in [
        "degree", "cm", "centimeter", "meter", "mile",
        "second", "minute", "hour", "day", "week",
        "month", "year", "foot", "feet", "inch", "yard",
    ]:
        expr = re.sub(f"{unit}(es)?(s)? *(\\^[0-9]+)?", "", expr)
    expr = re.sub(r"\^ *\\circ", "", expr)

    if len(expr) > 0 and expr[0] == "{" and expr[-1] == "}":
        expr = expr[1:-1]

    expr = re.sub(r",\\! *", "", expr)
    if _is_float(expr) and _is_int(float(expr)):
        expr = str(int(round(float(expr))))
    if "\\" in expr:
        try:
            expr = _parse_latex(expr)
        except Exception:
            pass

    # Edge case with mixed numbers and negative signs
    expr = re.sub("- *", "-", expr)

    expr = _inject_implicit_mixed_number(expr)
    expr = expr.replace(" ", "")

    # Drop remaining LaTeX braces
    expr = expr.replace("{", "")
    expr = expr.replace("}", "")

    # Case-insensitive for text answers
    expr = expr.lower()

    if _str_is_int(expr):
        expr = str(_str_to_int(expr))

    return expr


def _count_unknown_letters(expr: str) -> int:
    """Count unknown letter variables in an expression."""
    expr = expr.replace("sqrt", "")
    expr = expr.replace("frac", "")
    letters_in_expr = set([x for x in expr if x.isalpha()])
    return len(letters_in_expr)


def _should_allow_eval(expr: str) -> bool:
    """Check if expression is safe for sympy evaluation."""
    if _count_unknown_letters(expr) > 2:
        return False
    for bad_string in BAD_SUBSTRINGS:
        if bad_string in expr:
            return False
    for bad_regex in BAD_REGEXES:
        if re.search(bad_regex, expr) is not None:
            return False
    return True


def _are_equal_under_sympy(ground_truth_normalized: str, given_normalized: str) -> bool:
    """Check if two expressions are equal using sympy simplification."""
    are_equal = False
    try:
        expr = f"({ground_truth_normalized})-({given_normalized})"
        if _should_allow_eval(expr):
            sympy_diff = _sympy_parse(expr)
            simplified = sympy.simplify(sympy_diff)
            if simplified == 0:
                are_equal = True
    except Exception:
        pass
    return are_equal


def split_tuple(expr: str) -> list:
    """Split elements in a tuple/interval, handling formatted commas in large numbers.

    Args:
        expr: Expression that may be a tuple like "(1, 2)" or interval "[0, 1]".

    Returns:
        List of element strings. Single-element list if not a tuple.
    """
    expr = _strip_properly_formatted_commas(expr)
    if len(expr) == 0:
        return []
    if (
        len(expr) > 2
        and expr[0] in TUPLE_CHARS
        and expr[-1] in TUPLE_CHARS
        and all([ch not in expr[1:-1] for ch in TUPLE_CHARS])
    ):
        elems = [elem.strip() for elem in expr[1:-1].split(",")]
    else:
        elems = [expr]
    return elems


def grade_answer(given_answer: str, ground_truth: str) -> bool:
    """Grade a model's answer against the ground truth.

    Uses a two-stage normalization approach:
    1. MATH-benchmark normalization (Hendrycks) - lenient baseline
    2. Aggressive normalization - handles more varied formats

    For tuples/intervals, splits and compares element-wise.
    For fractions, requires exact match (no simplification).

    Args:
        given_answer: The model's extracted answer.
        ground_truth: The reference answer from the dataset.

    Returns:
        True if the answer is correct, False otherwise.
    """
    if given_answer is None:
        return False

    # Stage 1: MATH-benchmark normalization
    ground_truth_normalized_mathd = normalize_answer(ground_truth)
    given_answer_normalized_mathd = normalize_answer(given_answer)

    if ground_truth_normalized_mathd == given_answer_normalized_mathd:
        return True

    # Stage 2: Aggressive normalization
    ground_truth_normalized = _normalize(ground_truth)
    given_normalized = _normalize(given_answer)

    if ground_truth_normalized is None:
        return False

    if ground_truth_normalized == given_normalized:
        return True

    if len(given_normalized) == 0:
        return False

    # Tuple/interval comparison
    ground_truth_elems = split_tuple(ground_truth_normalized)
    given_elems = split_tuple(given_normalized)

    if len(ground_truth_elems) > 1 and (
        ground_truth_normalized[0] != given_normalized[0]
        or ground_truth_normalized[-1] != given_normalized[-1]
    ):
        is_correct = False
    elif len(ground_truth_elems) != len(given_elems):
        is_correct = False
    else:
        for ground_truth_elem, given_elem in zip(ground_truth_elems, given_elems):
            if _is_frac(ground_truth_elem) and _is_frac(given_elem):
                # Fractions must match exactly (no simplification)
                is_correct = ground_truth_elem == given_elem
            elif _str_is_int(ground_truth_elem) != _str_is_int(given_elem):
                # Integer ground truth requires strict match
                is_correct = False
            else:
                # Sympy equality check is disabled in upstream implementation
                # is_correct = _are_equal_under_sympy(ground_truth_elem, given_elem)
                is_correct = False
            if not is_correct:
                break

    return is_correct
