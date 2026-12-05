"""Verify game weighting, return visits and real-data profile/graph consistency."""

import pytest

from teammate.data import ROOT, load_network
from teammate.profiles import CareerProfiles, SeasonTotals, load_profiles


def test_per_game_uses_games_not_average_of_season_averages():
    profiles = CareerProfiles([
        SeasonTotals("A", "T", 2024, 1, (10, 2, 3, 1, 0)),
        SeasonTotals("A", "U", 2025, 9, (180, 38, 27, 9, 5)),
    ])
    assert profiles.per_game("A") == {"PTS": 19, "REB": 4, "AST": 3, "STL": 1, "BLK": 0.5}
    with pytest.raises(KeyError):
        profiles.per_game("missing")


def test_return_visits_are_one_franchise_with_total_games():
    profiles = CareerProfiles([
        SeasonTotals("A", "T", 2020, 2, (10, 0, 0, 0, 0)),
        SeasonTotals("A", "U", 2021, 3, (20, 0, 0, 0, 0)),
        SeasonTotals("A", "T", 2023, 4, (30, 0, 0, 0, 0)),
    ])
    assert profiles.teams_played("A") == [("T", 2020, 2023, 6), ("U", 2021, 2021, 3)]


def test_invalid_profile_counts_and_duplicates_are_rejected():
    with pytest.raises(ValueError):
        SeasonTotals("A", "T", 2025, 0, (0, 0, 0, 0, 0))
    with pytest.raises(ValueError):
        SeasonTotals("A", "T", 2025, 1, (0, 0, -1, 0, 0))
    row = SeasonTotals("A", "T", 2025, 1, (0, 0, 0, 0, 0))
    with pytest.raises(ValueError, match="Duplicate"):
        CareerProfiles([row, row])


def test_every_real_profile_has_exactly_the_graphs_appearance_counts():
    profiles = load_profiles(ROOT / "data" / "snapshot.json.gz")
    network = load_network()
    assert set(profiles.rows) == set(network.names)
    for player, rows in profiles.rows.items():
        assert {(row.team_id, row.season): row.games for row in rows} == network.careers[player]
    assert len(profiles.teams_played("2544")) == 3
    assert 26 < profiles.per_game("2544")["PTS"] < 28
