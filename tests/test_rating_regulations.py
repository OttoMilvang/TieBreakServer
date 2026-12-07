"""FIDE Rating Regulations B.02 - the 400-point rule (art. 8.3.1) and the minimum
number of games for a first rating (art. 7.1.4)."""

from decimal import Decimal

import pytest

from gacrux import rating


def test_8_3_1_a_difference_above_400_counts_as_400_below_2650():
    # 2000 against 1500: a difference of 500 counts as 400, which is PD 0.92 (392-411)
    assert rating.ComputeRatingChangeExpectedScore(2000, 1500) == Decimal("0.92")
    assert rating.ComputeRatingChangeExpectedScore(1500, 2000) == Decimal("0.08")


def test_8_3_1_the_full_difference_is_used_from_2650():
    # 2700 against 2200: the difference of 500 stands, which is PD 0.96 (485-517)
    assert rating.ComputeRatingChangeExpectedScore(2700, 2200) == Decimal("0.96")
    # the opponent below 2650 still has the difference capped
    assert rating.ComputeRatingChangeExpectedScore(2200, 2700) == Decimal("0.08")


def test_8_3_1_differences_up_to_400_are_unchanged():
    for diff in (0, 3, 150, 400):
        assert rating.ComputeRatingChangeExpectedScore(1800 + diff, 1800) == rating.ComputeExpectedScore(1800 + diff, 1800)


def test_the_tie_break_expected_score_keeps_the_full_table():
    # PTP and the other tie-breaks are not rating changes, so no 400-point rule there
    assert rating.ComputeExpectedScore(2000, 1500) == Decimal("0.96")


def test_b01_1_4_6_the_norm_floor_raises_only_the_lowest_opponent():
    # B.01 art. 1.4.6 - GM norm floor 2200; the norm name is case-insensitive
    opponents = [2100, 2150, 2500, 2500, 2500, 2500, 2500, 2500, 2500]
    floored = [2200, 2150, 2500, 2500, 2500, 2500, 2500, 2500, 2500]
    for norm in ("GM", "gm"):
        assert rating.ComputeTournamentPerformanceRating(Decimal("6.5"), opponents, norm) \
            == rating.ComputeTournamentPerformanceRating(Decimal("6.5"), floored)
    # an opponent above the floor is not touched
    above = [2300] + opponents[2:] + [2400]
    assert rating.ComputeTournamentPerformanceRating(Decimal("6.5"), above, "gm") \
        == rating.ComputeTournamentPerformanceRating(Decimal("6.5"), above)


@pytest.fixture
def simulation():
    ratingsimulation = pytest.importorskip("gacrux.ratingsimulation")
    sim = object.__new__(ratingsimulation.ratingsimulation)
    sim.rfloor = 1400
    sim.newfloor = 1400
    return sim


def unrated_player():
    return {"playerno": 1, "rating": 0, "strength": 1600, "junior": False,
            "kfactor": Decimal("40"), "ratedGames": 0, "game_list": []}


def games(n, points="0.5", opprating=1700):
    return [{"points": Decimal(points), "opprating": opprating, "expected": Decimal("0.0")} for _ in range(n)]


def test_7_1_4_four_games_give_no_first_rating(simulation):
    player = unrated_player()
    simulation.update_new_rating(player, games(4), False)
    assert player["rating"] == 0
    assert len(player["game_list"]) == 4      # kept for the next event


def test_7_1_4_five_games_give_a_first_rating(simulation):
    player = unrated_player()
    simulation.update_new_rating(player, games(3), False)
    simulation.update_new_rating(player, games(2), False)
    # Ra = (5 x 1700 + 2 x 1800) / 7 = 1729 (rounded), p = 3.5 / 7 = 0.50, dp = 0
    assert player["rating"] == 1729
    assert player["ratedGames"] == 5
