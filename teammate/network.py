"""An undirected, unweighted graph of verified same-team game appearances."""

from collections import deque
from dataclasses import dataclass
from itertools import combinations
import unicodedata


def search_key(value: str) -> str:
    """Normalize accents, casing and punctuation for human name search."""
    return "".join(char for char in unicodedata.normalize("NFKD", value).casefold()
                   if char.isalnum())


@dataclass(frozen=True)
class GameRoster:
    """Players with positive minutes for one team-game.

    Invariants: nonempty IDs; regular-season game ID; unique nonempty players;
    at least one appearance. Season is its end year. Date is ISO YYYY-MM-DD.
    """

    game_id: str
    team_id: str
    season: int
    date: str
    players: tuple[str, ...]

    def __post_init__(self) -> None:
        from datetime import date
        if not self.game_id.startswith("002") or not self.team_id:
            raise ValueError("Expected regular-season game and team IDs")
        if not self.players or any(not p for p in self.players) or len(set(self.players)) != len(self.players):
            raise ValueError("Roster must contain distinct nonempty player IDs")
        if not isinstance(self.season, int):
            raise ValueError("Season end year must be an integer")
        date.fromisoformat(self.date)


@dataclass
class LinkEvidence:
    """Positive count of shared appearances for one team-season and a witness game.

    Invariant: games >= 1; sample_game/sample_date refer to an input GameRoster.
    Constructed and updated only while building TeammateNetwork.
    """

    team_id: str
    season: int
    games: int
    sample_game: str
    sample_date: str


class TeammateNetwork:
    """Domain graph with player profiles and game evidence.

    Invariants: IDs, not names, identify players; adjacency is symmetric and has
    no self-loops; every edge has at least one same-team game witness; each
    (game_id, team_id) is unique. Only players in the selected games are nodes.
    Public query methods do not mutate the graph. Callers must not mutate stores.
    """

    def __init__(self, names: dict[str, str], teams: dict[str, dict], rosters: list[GameRoster]):
        self.teams = teams
        self.rosters = tuple(rosters)
        self.names: dict[str, str] = {}
        self.adjacency: dict[str, set[str]] = {}
        self.evidence: dict[tuple[str, str], dict[tuple[str, int], LinkEvidence]] = {}
        self.careers: dict[str, dict[tuple[str, int], int]] = {}
        seen = set()
        for roster in self.rosters:
            identity = (roster.game_id, roster.team_id)
            if identity in seen:
                raise ValueError(f"Duplicate team-game: {identity}")
            seen.add(identity)
            if roster.team_id not in teams:
                raise ValueError(f"Unknown team: {roster.team_id}")
            context = (roster.team_id, roster.season)
            for player in roster.players:
                if player not in names or not names[player].strip():
                    raise ValueError(f"Unknown or unnamed player: {player}")
                self.names[player] = names[player]
                self.adjacency.setdefault(player, set())
                career = self.careers.setdefault(player, {})
                career[context] = career.get(context, 0) + 1
            for left, right in combinations(sorted(roster.players), 2):
                self.adjacency[left].add(right)
                self.adjacency[right].add(left)
                contexts = self.evidence.setdefault((left, right), {})
                if context in contexts:
                    contexts[context].games += 1
                else:
                    contexts[context] = LinkEvidence(roster.team_id, roster.season, 1,
                                                     roster.game_id, roster.date)

    def _require(self, *players: str) -> None:
        for player in players:
            if player not in self.names:
                raise KeyError(f"Player not in selected data: {player}")

    def search(self, query: str) -> list[str]:
        """Return name substring matches, accent/punctuation insensitive, sorted by name/ID."""
        needle = search_key(query)
        return sorted((p for p, name in self.names.items() if needle in search_key(name)),
                      key=lambda p: (self.names[p], p))

    def shortest_path(self, start: str, end: str) -> list[str] | None:
        """Return a minimum-hop path using BFS, [start] for self, None if disconnected.

        Raises KeyError for IDs outside the selected graph. Equal-length paths
        need not have a particular ordering. Runtime O(V+E), auxiliary space O(V).
        """
        self._require(start, end)
        queue = deque([start])
        parents: dict[str, str | None] = {start: None}
        while queue:
            current = queue.popleft()
            if current == end:
                path = []
                cursor: str | None = end
                while cursor is not None:
                    path.append(cursor)
                    cursor = parents[cursor]
                return path[::-1]
            for neighbor in self.adjacency[current]:
                if neighbor not in parents:
                    parents[neighbor] = current
                    queue.append(neighbor)
        return None

    def shared_games(self, left: str, right: str) -> tuple[LinkEvidence, ...]:
        """Return team-season evidence, most shared games first; self has no edge."""
        self._require(left, right)
        contexts = self.evidence.get(tuple(sorted((left, right))), {})
        return tuple(sorted(contexts.values(), key=lambda e: (-e.games, e.season, e.team_id)))

    def ranking(self, limit: int = 30) -> list[str]:
        """Rank by unique direct neighbors (degree), breaking ties by name then ID."""
        if limit < 0:
            raise ValueError("Limit must be nonnegative")
        return sorted(self.names, key=lambda p: (-len(self.adjacency[p]), self.names[p], p))[:limit]

    def common_teammates(self, left: str, right: str) -> list[str]:
        """Return the sorted intersection of two direct-neighbor sets."""
        self._require(left, right)
        return sorted(self.adjacency[left] & self.adjacency[right], key=lambda p: (self.names[p], p))

    def ranking_position(self, player: str) -> int:
        """Return one-based degree ranking position in O(V) time, O(1) space.

        Uses exactly the same name/ID tie-breaks as ranking(). Raises KeyError
        for an unknown player. Equal degrees occupy distinct ordered positions.
        """
        self._require(player)
        target = (-len(self.adjacency[player]), self.names[player], player)
        return 1 + sum((-len(peers), self.names[other], other) < target
                       for other, peers in self.adjacency.items())

    def scanned_shortest_path(self, start: str, end: str) -> list[str] | None:
        """Reference alternative: BFS that scans raw team-game rosters at every expansion.

        Same correctness as indexed BFS; O(V*A) worst-case time where A is total
        appearances. Does not build or consult adjacency. Used for comparisons.
        """
        self._require(start, end)
        queue = deque([(start, [start])])
        seen = {start}
        while queue:
            current, path = queue.popleft()
            if current == end:
                return path
            for roster in self.rosters:
                if current in roster.players:
                    for player in roster.players:
                        if player not in seen:
                            seen.add(player)
                            queue.append((player, path + [player]))
        return None
