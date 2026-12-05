"""Contract tests with an independent all-pairs oracle and adversarial paths."""

import random

import pytest

from teammate.network import GameRoster, TeammateNetwork

TEAMS = {"T": {"name": "Test team", "abbreviation": "TST"},
         "U": {"name": "Other team", "abbreviation": "OTH"}}


def graph(edges, isolated=()):
    """Create small synthetic fixtures only; production app always uses real data."""
    players = set(isolated) | {p for edge in edges for p in edge}
    rosters = [GameRoster(f"002{i:07d}", "T", 2025, "2025-01-01", tuple(edge))
               for i, edge in enumerate(list(edges) + [(p,) for p in isolated])]
    return TeammateNetwork({p: p for p in players}, TEAMS, rosters)


def test_falsification_shortest_path_against_independent_oracle():
    """Fails for DFS-as-shortest-path, direct-only queries, and invalid shortcuts."""
    generator = random.Random(507)
    for size in range(2, 10):
        nodes = [str(i) for i in range(size)]
        edges = [(a, b) for index, a in enumerate(nodes) for b in nodes[index + 1:]
                 if generator.random() < 0.3]
        network = graph(edges, isolated=nodes)
        infinity = float("inf")
        distance = {(a, b): 0 if a == b else infinity for a in nodes for b in nodes}
        for a, b in edges:
            distance[a, b] = distance[b, a] = 1
        # Floyd-Warshall is independent of BFS and adjacency construction.
        for k in nodes:
            for a in nodes:
                for b in nodes:
                    distance[a, b] = min(distance[a, b], distance[a, k] + distance[k, b])
        for a in nodes:
            for b in nodes:
                path = network.shortest_path(a, b)
                if distance[a, b] == infinity:
                    assert path is None
                else:
                    assert path[0] == a and path[-1] == b
                    assert len(path) - 1 == distance[a, b]
                    assert all(network.shared_games(x, y) for x, y in zip(path, path[1:]))


def test_long_branch_does_not_win_over_short_branch():
    network = graph([("A", "B"), ("B", "C"), ("C", "D"), ("D", "Z"), ("A", "Y"), ("Y", "Z")])
    assert network.shortest_path("A", "Z") == ["A", "Y", "Z"]


def test_disconnected_self_unknown_and_reference_agreement():
    network = graph([("A", "B"), ("B", "C"), ("C", "A")], isolated=["X"])
    assert network.shortest_path("A", "X") is None
    assert network.shortest_path("A", "A") == ["A"]
    with pytest.raises(KeyError):
        network.shortest_path("missing", "A")
    for a in network.names:
        for b in network.names:
            fast, slow = network.shortest_path(a, b), network.scanned_shortest_path(a, b)
            assert (None if fast is None else len(fast)) == (None if slow is None else len(slow))


def test_trade_same_season_is_not_sufficient_for_edge():
    network = graph([("A", "B"), ("B", "C")])
    assert not network.shared_games("A", "C")
    assert network.shortest_path("A", "C") == ["A", "B", "C"]


def test_evidence_counts_and_degree_ignore_repeated_appearances():
    network = graph([("A", "B"), ("A", "B"), ("B", "C")])
    assert len(network.adjacency["A"]) == 1
    evidence = network.shared_games("B", "A")
    assert len(evidence) == 1 and evidence[0].games == 2
    assert evidence[0].sample_game == "0020000000"
    assert network.ranking(3) == ["B", "A", "C"]
    assert network.common_teammates("A", "C") == ["B"]
    assert network.shared_games("A", "A") == ()
    assert network.ranking(0) == []
    with pytest.raises(ValueError):
        network.ranking(-1)


def test_player_ids_keep_identical_names_separate_and_search_handles_accents():
    network = TeammateNetwork({"1": "Same Name", "2": "Same Name", "3": "Luka Dončić"}, TEAMS,
                              [GameRoster("0020000001", "T", 2025, "2025-01-01", ("1", "3")),
                               GameRoster("0020000002", "T", 2025, "2025-01-02", ("2",))])
    assert network.search("same name") == ["1", "2"]
    assert network.search("DONCIC") == ["3"]
    assert network.shortest_path("1", "2") is None


def test_symmetric_clique_and_no_self_edges():
    network = graph([("A", "B", "C")])
    for player in network.names:
        assert player not in network.adjacency[player]
        assert len(network.adjacency[player]) == 2
        for peer in network.adjacency[player]:
            assert player in network.adjacency[peer]


def test_individual_rank_matches_full_ranking_including_ties_and_isolates():
    network = graph([("A", "B"), ("B", "C")], isolated=["X"])
    assert network.ranking_position("B") == 1
    for position, player in enumerate(network.ranking(len(network.names)), start=1):
        assert network.ranking_position(player) == position
    assert network.ranking_position("X") == 4
    with pytest.raises(KeyError):
        network.ranking_position("missing")


def test_bad_rosters_and_unresolved_joins_fail_loudly():
    with pytest.raises(ValueError):
        GameRoster("0020000001", "T", 2025, "2025-01-01", ("A", "A"))
    with pytest.raises(ValueError):
        GameRoster("0030000001", "T", 2025, "2025-01-01", ("A",))
    with pytest.raises(ValueError):
        GameRoster("0020000001", "T", 2025, "bad-date", ("A",))
    roster = GameRoster("0020000001", "T", 2025, "2025-01-01", ("A",))
    with pytest.raises(ValueError, match="Duplicate"):
        TeammateNetwork({"A": "A"}, TEAMS, [roster, roster])
    with pytest.raises(ValueError, match="Unknown or unnamed"):
        TeammateNetwork({}, TEAMS, [roster])
    with pytest.raises(ValueError, match="Unknown team"):
        TeammateNetwork({"A": "A"}, {}, [roster])
