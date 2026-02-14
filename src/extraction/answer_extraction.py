"""
Multi-format answer extraction from model-generated text.

Supports a cascade of extraction patterns:
1. "final answer is $...$. I hope" (instruction-tuned Llama format)
2. \\boxed{...} (LaTeX boxed answers with brace-depth tracking)
3. "he answer is" (general answer pattern)
4. ```output...``` (program output blocks)
5. Last numeric value as fallback

Based on the extraction logic from the ETS evaluation codebase.
"""

import re

import regex


def _fix_fracs(string: str) -> str:
    """Fix shorthand LaTeX fractions like \\frac1b -> \\frac{1}{b}."""
    substrs = string.split("\\frac")
    new_str = substrs[0]
    if len(substrs) > 1:
        substrs = substrs[1:]
        for substr in substrs:
            new_str += "\\frac"
            if len(substr) > 0 and substr[0] == "{":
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
        if "sqrt" not in a:
            a = int(a)
        if "sqrt" not in b:
            b = int(b)
        assert string == "{}/{}".format(a, b)
        new_string = "\\frac{" + str(a) + "}{" + str(b) + "}"
        return new_string
    except Exception:
        return string


def _fix_sqrt(string: str) -> str:
    """Fix shorthand \\sqrt3 -> \\sqrt{3}."""
    _string = re.sub(r"\\sqrt(-?[0-9.a-zA-Z]+)", r"\\sqrt{\1}", string)
    _string = re.sub(r"\\sqrt\s+(\w+)$", r"\\sqrt{\1}", _string)
    return _string


def _fix_tan(string: str) -> str:
    """Fix shorthand \\tan3 -> \\tan{3}."""
    _string = re.sub(r"\\tan(-?[0-9.a-zA-Z]+)", r"\\tan{\1}", string)
    _string = re.sub(r"\\tan\s+(\w+)$", r"\\tan{\1}", _string)
    return _string


def strip_string(string: str) -> str:
    """Normalize a mathematical answer string.

    Applies a series of transformations to standardize LaTeX math expressions:
    - Remove linebreaks and inverse spaces
    - Normalize fraction/sqrt/tan notation
    - Remove units, dollar signs, and degree symbols
    - Fix decimal representations

    Args:
        string: Raw answer string to normalize.

    Returns:
        Normalized answer string.
    """
    string = str(string).strip()
    string = string.replace("\n", "")
    string = string.rstrip(".")
    string = string.replace("\\!", "")

    if string.startswith("\\text{") and string.endswith("}"):
        string = string.split("{", 1)[1][:-1]

    # Replace tfrac, dfrac, cfrac with frac
    string = string.replace("tfrac", "frac")
    string = string.replace("dfrac", "frac")
    string = string.replace("cfrac", "frac")

    # Remove \left and \right
    string = string.replace("\\left", "")
    string = string.replace("\\right", "")

    # Remove trailing \text{...} units
    _string = re.sub(r"\\text{.*?}$", "", string).strip()
    if _string != "" and _string != string:
        string = _string

    # Remove degrees
    string = string.replace("^{\\circ}", "").strip()
    string = string.replace("^\\circ", "").strip()

    # Remove measurement units
    string = regex.sub(r"\{(c|m)?m\}(\^(2|3))?", "", string).strip()
    string = regex.sub(r"p\.m\.$", "", string).strip()
    string = regex.sub(r"(\d)\s*t$", r"\1", string).strip()

    # Remove dollar signs
    string = string.replace("\\$", "")
    string = string.replace("$", "")

    string = string.replace("x\\in", "")

    # Handle percentage
    string = string.replace("\\%", "%")
    string = string.replace("\\%", "%")

    # Fix decimal representations
    string = string.replace(" .", " 0.")
    string = string.replace("{.", "{0.")

    # Handle cdot
    string = string.replace("\\cdot", "")

    # Handle infinity
    string = string.replace("infinity", "\\infty")
    if "\\infty" not in string:
        string = string.replace("inf", "\\infty")
    string = string.replace("+\\inity", "\\infty")

    # Remove formatting commands
    string = string.replace("\\mathbf", "")
    string = string.replace("\\mathrm", "")
    string = re.sub(r"\\mbox{.*?}", "", string)

    # Handle complex number notation
    if "j" in string and "i" not in string:
        string = string.replace("j", "i")

    # Remove trailing zeros after decimal
    string = re.sub(r"(\d+)\.0+([^\d])", r"\1\2", string)
    string = re.sub(r"(\d+)\.0+$", r"\1", string)

    if len(string) == 0:
        return string
    if string[0] == ".":
        string = "0" + string

    string = _fix_sqrt(string)
    string = _fix_tan(string)
    string = string.replace(" ", "")

    string = _fix_fracs(string)
    string = _fix_a_slash_b(string)

    string = regex.sub(r"(\\|,|\.)+$", "", string)

    return string


def extract_boxed_answers(text: str) -> list:
    """Extract answers from LaTeX \\boxed{...} expressions.

    Uses brace-depth tracking to correctly handle nested braces.

    Args:
        text: Text containing boxed expressions.

    Returns:
        List of extracted answer strings.
    """
    answers = []
    for piece in text.split("boxed{")[1:]:
        n = 0
        for i in range(len(piece)):
            if piece[i] == "{":
                n += 1
            elif piece[i] == "}":
                n -= 1
                if n < 0:
                    if i + 1 < len(piece) and piece[i + 1] == "%":
                        answers.append(piece[: i + 1])
                    else:
                        answers.append(piece[:i])
                    break
    return answers


def extract_program_output(pred_str: str) -> str:
    """Extract output from ```output...``` code blocks.

    Args:
        pred_str: Model-generated text potentially containing code output blocks.

    Returns:
        Extracted program output, or empty string if not found.
    """
    if "```output" not in pred_str:
        return ""
    if "```output" in pred_str:
        pred_str = pred_str.split("```output")[-1]
    if "```" in pred_str:
        pred_str = pred_str.split("```")[0]
    return pred_str.strip()


def extract_answer(pred_str: str, exhaust: bool = False):
    """Extract the final answer from model-generated text.

    Tries a cascade of extraction strategies in priority order:
    1. "final answer is $...$. I hope" pattern
    2. \\boxed{...} LaTeX expressions
    3. "he answer is" phrase
    4. Program output blocks
    5. Last numeric value as fallback

    Args:
        pred_str: Full model-generated text.
        exhaust: If True, return all found answers as a list.
                 If False, return only the last match.

    Returns:
        Extracted answer string (or list of strings if exhaust=True).
        Returns empty string if no answer found.
    """
    pred = []
    if "final answer is $" in pred_str and "$. I hope" in pred_str:
        tmp = pred_str.split("final answer is $", 1)[1]
        pred = [tmp.split("$. I hope", 1)[0].strip()]
    elif "boxed" in pred_str:
        pred = extract_boxed_answers(pred_str)
    elif "he answer is" in pred_str:
        pred = [pred_str.split("he answer is")[-1].strip()]
    else:
        program_output = extract_program_output(pred_str)
        if program_output != "":
            pred.append(program_output)
        else:
            pattern = r"-?\d*\.?\d+"
            ans = re.findall(pattern, pred_str.replace(",", ""))
            if len(ans) >= 1:
                ans = ans[-1]
            else:
                ans = ""
            if ans:
                pred.append(ans)

    # Clean up each extracted answer
    _pred = []
    for ans in pred:
        ans = ans.strip().split("\n")[0]
        ans = ans.lstrip(":")
        ans = ans.rstrip(".")
        ans = ans.rstrip("/")
        ans = strip_string(ans)
        _pred.append(ans)

    if exhaust:
        return _pred
    else:
        return _pred[-1] if _pred else ""
