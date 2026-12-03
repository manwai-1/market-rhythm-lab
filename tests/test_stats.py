"""Locked Bull/Bear stats and regime labels. Figures here are fixtures."""

from datetime import date, timedelta

from scanner.stats import cell_from_observations, summarize


def _dated(year: int, values: list[float]) -> list[tuple[date, float]]:
    start = date(year, 6, 1)
    return [(start + timedelta(days=index), value) for index, value in enumerate(values)]


def _cell(first: list[float], second: list[float]):
    return cell_from_observations(_dated(2010, first) + _dated(2018, second))


def test_summarize_is_symmetrical_and_keeps_flats_in_the_denominator():
    stats = summarize([0.02, -0.01, 0.0, 0.03])
    assert stats["sample_count"] == 4
    assert stats["bull_win_rate"] == 0.5
    assert stats["bear_win_rate"] == 0.25
    assert stats["flat_rate"] == 0.25
    assert stats["dominant_direction"] == "Bull"
    assert stats["directional_win_rate"] == 0.5
    assert stats["worst_loss"] == -0.01


def test_bear_worst_loss_is_the_adverse_positive_move_signed_negative():
    stats = summarize([-0.04, 0.05, -0.03])
    assert stats["dominant_direction"] == "Bear"
    assert stats["worst_loss"] == -0.05


def test_no_losing_period_is_zero_not_a_positive_number():
    assert summarize([0.01, 0.02])["worst_loss"] == 0.0
    assert summarize([-0.02, -0.01])["worst_loss"] == 0.0


def test_exact_zero_mean_has_no_dominant_direction():
    stats = summarize([0.01, -0.01])
    assert stats["mean_return"] == 0.0
    assert stats["dominant_direction"] is None
    assert stats["directional_win_rate"] is None
    assert stats["worst_loss"] is None


def test_verified_edge_requires_the_same_direction_and_55_percent_in_both_halves():
    bull = [0.02] * 11 + [-0.01] * 9
    cell = _cell(bull, bull)
    assert cell["classification"] == "Verified Edge"
    assert cell["first_half"]["directional_win_rate"] == 0.55
    assert cell["second_half"]["directional_win_rate"] == 0.55


def test_zero_mean_cannot_be_verified_edge():
    flat = [0.01, -0.01] * 10
    cell = _cell(flat, flat)
    assert cell["first_half"]["dominant_direction"] is None
    assert cell["classification"] == "Noise"


def test_emerging_is_first_half_below_55_and_second_half_at_least_60():
    weak = [0.02] * 10 + [-0.01] * 10
    strong = [0.02] * 12 + [-0.01] * 8
    cell = _cell(weak, strong)
    assert cell["first_half"]["directional_win_rate"] == 0.5
    assert cell["second_half"]["directional_win_rate"] == 0.6
    assert cell["classification"] == "Emerging"


def test_emerging_treats_a_directionless_first_half_as_not_significant():
    strong = [0.02] * 12 + [-0.01] * 8
    cell = _cell([0.01, -0.01], strong)
    assert cell["first_half"]["dominant_direction"] is None
    assert cell["classification"] == "Emerging"


def test_emerging_does_not_fire_when_the_recent_half_is_under_60():
    weak = [0.02] * 10 + [-0.01] * 10
    almost = [0.02] * 11 + [-0.01] * 9
    assert _cell(weak, almost)["classification"] == "Noise"


def test_decayed_requires_an_observed_second_half_under_50():
    first = [0.03] * 11 + [-0.01] * 9
    # Nine large down days and eleven small up days: mean is negative, bear rate is 0.45.
    second = [-0.05] * 9 + [0.01] * 11
    cell = _cell(first, second)
    assert cell["first_half"]["directional_win_rate"] == 0.55
    assert cell["second_half"]["dominant_direction"] == "Bear"
    assert cell["second_half"]["directional_win_rate"] == 0.45
    assert cell["classification"] == "Decayed"


def test_second_half_at_exactly_50_percent_is_noise_not_decayed():
    first = [0.03] * 11 + [-0.01] * 9
    second = [-0.04] * 10 + [0.01] * 10
    cell = _cell(first, second)
    assert cell["second_half"]["directional_win_rate"] == 0.5
    assert cell["classification"] == "Noise"


def test_empty_second_half_is_not_decayed():
    first = [0.03] * 11 + [-0.01] * 9
    cell = _cell(first, [])
    assert cell["second_half"]["sample_count"] == 0
    assert cell["classification"] == "Noise"


def test_opposite_directions_with_strong_win_rates_are_noise():
    bull = [0.02] * 14 + [-0.01] * 6
    bear = [-0.02] * 14 + [0.01] * 6
    assert _cell(bull, bear)["classification"] == "Noise"


def test_no_observations_have_a_null_classification():
    cell = cell_from_observations([])
    assert cell["classification"] is None
    assert cell["sample_count"] == 0
    assert cell["mean_return"] is None


def test_regime_split_uses_the_realization_year():
    observations = _dated(2015, [0.02]) + _dated(2016, [-0.03])
    cell = cell_from_observations(observations)
    assert cell["first_half"]["sample_count"] == 1
    assert cell["second_half"]["sample_count"] == 1
    assert cell["first_half"]["dominant_direction"] == "Bull"
    assert cell["second_half"]["dominant_direction"] == "Bear"
