"""Tests for answer extraction functions."""

from src.extraction.answer_extraction import extract_answer, extract_boxed_answers, strip_string
from src.extraction.model_extractors import extract_shepherd_answer, extract_gsm_answer


class TestExtractBoxedAnswers:
    def test_simple_boxed(self):
        assert extract_boxed_answers("The answer is \\boxed{42}") == ["42"]

    def test_nested_braces(self):
        assert extract_boxed_answers("\\boxed{\\frac{1}{2}}") == ["\\frac{1}{2}"]

    def test_multiple_boxed(self):
        text = "\\boxed{1} and \\boxed{2}"
        assert extract_boxed_answers(text) == ["1", "2"]

    def test_no_boxed(self):
        assert extract_boxed_answers("No boxed answer here") == []


class TestExtractAnswer:
    def test_final_answer_pattern(self):
        text = "So the final answer is $42$. I hope it is correct."
        assert extract_answer(text) == "42"

    def test_boxed_pattern(self):
        text = "Therefore \\boxed{7}"
        assert extract_answer(text) == "7"

    def test_the_answer_is_pattern(self):
        text = "After calculation, the answer is 15."
        result = extract_answer(text)
        assert "15" in result

    def test_last_number_fallback(self):
        text = "Computing step by step we get 3, then 5, then 8"
        assert extract_answer(text) == "8"


class TestExtractShepherdAnswer:
    def test_valid_format(self):
        text = "Step 1 ки Step 2 ки The answer is: 42 ки"
        assert extract_shepherd_answer(text) == "42"

    def test_none_input(self):
        assert extract_shepherd_answer(None) == "[invalid]"

    def test_no_match(self):
        assert extract_shepherd_answer("No pattern here") == "[invalid]"


class TestExtractGsmAnswer:
    def test_valid_format(self):
        text = "The answer is: 42"
        assert extract_gsm_answer(text) == "42"

    def test_with_commas(self):
        text = "The answer is: 1,234"
        assert extract_gsm_answer(text) == "1234"

    def test_no_match(self):
        assert extract_gsm_answer("No answer here") == "[invalid]"


class TestStripString:
    def test_removes_latex_formatting(self):
        assert strip_string("\\left(3\\right)") == "(3)"

    def test_normalizes_fracs(self):
        result = strip_string("\\dfrac{1}{2}")
        assert "frac" in result

    def test_empty_string(self):
        assert strip_string("") == ""
