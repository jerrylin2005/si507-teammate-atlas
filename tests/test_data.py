"""Real snapshot integration checks: provenance, edge witnesses, and era boundaries."""

from hashlib import sha256
import json

import pytest

from teammate.data import ROOT, load_network


@pytest.fixture(scope="module")
def network():
    """Build the real full-era graph once for integration tests."""
    return load_network()


def test_snapshot_checksum_and_manifest_counts(network):
    manifest = json.loads((ROOT / "data" / "manifest.json").read_text(encoding="utf-8"))
    assert sha256((ROOT / "data" / "snapshot.json.gz").read_bytes()).hexdigest() == manifest["snapshot_sha256"]
    assert len(network.names) == manifest["players"]
    assert len(network.rosters) == manifest["team_games"]
    assert sum(len(r.players) for r in network.rosters) == manifest["appearances"]


def test_every_real_edge_has_a_matching_game_witness(network):
    lookup = {(r.game_id, r.team_id): r for r in network.rosters}
    for (a, b), contexts in network.evidence.items():
        assert a != b and a in network.adjacency[b] and b in network.adjacency[a]
        for (team, season), evidence in contexts.items():
            roster = lookup[evidence.sample_game, team]
            assert a in roster.players and b in roster.players
            assert roster.season == season and roster.date == evidence.sample_date
            assert evidence.games > 0


def test_era_filter_removes_outside_appearances():
    network = load_network(years=(1997, 1997))
    assert all(r.season == 1997 for r in network.rosters)
    assert "201939" not in network.names  # Curry did not appear in 1996-97.
    assert "893" in network.names  # Jordan did.
    assert all(e.season == 1997 for contexts in network.evidence.values() for e in contexts.values())


def test_known_real_connection_is_direct_and_same_player_zero_steps(network):
    assert network.shortest_path("201939", "202691") == ["201939", "202691"]  # Curry / Thompson
    assert network.shortest_path("893", "893") == ["893"]
