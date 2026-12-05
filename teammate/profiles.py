"""Game-weighted five-stat player profiles from the bundled real snapshot."""

from dataclasses import dataclass
import gzip
import json
from pathlib import Path

STAT_NAMES = ("PTS", "REB", "AST", "STL", "BLK")


@dataclass(frozen=True)
class SeasonTotals:
    """One player's team-season totals. Games > 0; five counts are nonnegative ints."""

    player_id: str
    team_id: str
    season: int
    games: int
    counts: tuple[int, ...]

    def __post_init__(self):
        if not self.player_id or not self.team_id or self.games <= 0:
            raise ValueError("Profile totals require IDs and positive games")
        if len(self.counts) != 5 or any(not isinstance(n, int) or n < 0 for n in self.counts):
            raise ValueError("Expected five nonnegative integer statistics")


class CareerProfiles:
    """Per-player indexed season totals; no fabricated zeros for missing profiles.

    Invariants: unique player/team/season keys; each row has positive games.
    Averages are sum(counts) / sum(games), never an average of season averages.
    Coverage is the snapshot's seasons, not necessarily the player's full career.
    """

    def __init__(self, rows: list[SeasonTotals]):
        self.rows: dict[str, list[SeasonTotals]] = {}
        seen = set()
        for row in rows:
            key = (row.player_id, row.team_id, row.season)
            if key in seen:
                raise ValueError("Duplicate player/team/season totals")
            seen.add(key)
            self.rows.setdefault(row.player_id, []).append(row)

    def per_game(self, player: str) -> dict[str, float]:
        """Raise KeyError for missing profiles; aggregate all included games in O(S)."""
        rows = self.rows[player]
        games = sum(row.games for row in rows)
        return {name: sum(row.counts[i] for row in rows) / games
                for i, name in enumerate(STAT_NAMES)}

    def teams_played(self, player: str) -> list[tuple[str, int, int, int]]:
        """Return franchises with first/last included seasons and games, allowing gaps."""
        teams = {}
        for row in self.rows[player]:
            first, last, games = teams.get(row.team_id, (row.season, row.season, 0))
            teams[row.team_id] = (min(first, row.season), max(last, row.season), games + row.games)
        return sorted(((team, *values) for team, values in teams.items()), key=lambda row: (row[1], row[0]))


def load_profiles(path: Path) -> CareerProfiles:
    """Load optional season statistics; older snapshots yield unavailable profiles."""
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        data = json.load(handle)
    return CareerProfiles([SeasonTotals(*row[:4], tuple(row[4:]))
                           for row in data.get("player_season_totals", [])])
