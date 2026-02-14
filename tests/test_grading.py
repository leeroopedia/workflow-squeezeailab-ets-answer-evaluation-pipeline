"""Tests for answer grading."""

from src.grading.grader import grade_answer, split_tuple


class TestGradeAnswer:
    def test_exact_match(self):
        assert grade_answer("42", "42") is True

    def test_none_answer(self):
        assert grade_answer(None, "42") is False

    def test_latex_fraction(self):
        assert grade_answer("\\frac{1}{2}", "\\frac{1}{2}") is True

    def test_different_answers(self):
        assert grade_answer("41", "42") is False

    def test_latex_normalization(self):
        # dfrac should normalize to frac
        assert grade_answer("\\dfrac{1}{2}", "\\frac{1}{2}") is True

    def test_whitespace_handling(self):
        assert grade_answer(" 42 ", "42") is True


class TestSplitTuple:
    def test_single_element(self):
        assert split_tuple("42") == ["42"]

    def test_tuple_pair(self):
        assert split_tuple("(1, 2)") == ["1", "2"]

    def test_empty_string(self):
        assert split_tuple("") == []

    def test_bracket_interval(self):
        assert split_tuple("[0, 1]") == ["0", "1"]
