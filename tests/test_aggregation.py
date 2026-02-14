"""Tests for score aggregation strategies."""

import pytest

from src.aggregation.strategies import agg_last, agg_mean, agg_min, agg_prod, get_aggregation_func


class TestAggMin:
    def test_empty_list(self):
        assert agg_min([]) == 0.0

    def test_single_score(self):
        assert agg_min([0.5]) == 0.5

    def test_returns_minimum(self):
        assert agg_min([0.9, 0.3, 0.7]) == 0.3

    def test_handles_none(self):
        assert agg_min([0.8, None, 0.6]) == 0.6


class TestAggMean:
    def test_empty_list(self):
        assert agg_mean([]) == 0.0

    def test_single_score(self):
        assert agg_mean([0.5]) == 0.5

    def test_returns_mean(self):
        assert abs(agg_mean([0.2, 0.4, 0.6]) - 0.4) < 1e-7


class TestAggProd:
    def test_empty_list(self):
        assert agg_prod([]) == 0.0

    def test_single_score(self):
        assert agg_prod([0.5]) == 0.5

    def test_returns_product(self):
        assert abs(agg_prod([0.5, 0.5]) - 0.25) < 1e-7


class TestAggLast:
    def test_empty_list(self):
        assert agg_last([]) == 0.0

    def test_returns_last(self):
        assert agg_last([0.1, 0.2, 0.9]) == 0.9

    def test_handles_none_last(self):
        assert agg_last([0.5, None]) == 0.0


class TestGetAggregationFunc:
    def test_valid_names(self):
        for name in ["min", "mean", "prod", "last"]:
            func = get_aggregation_func(name)
            assert callable(func)

    def test_invalid_name(self):
        with pytest.raises(ValueError):
            get_aggregation_func("unknown")
