"""Load and validate the bundled snapshot; no network is needed by the app."""

from pathlib import Path
import gzip
import json

from teammate.network import GameRoster, TeammateNetwork

ROOT = Path(__file__).resolve().parents[1]


def load_network(path: Path | None = None, years: tuple[int, int] | None = None) -> TeammateNetwork:
    """Load a snapshot, optionally restricting edges to inclusive season end years."""
    source = path or ROOT / "data" / "snapshot.json.gz"
    with gzip.open(source, "rt", encoding="utf-8") as handle:
        payload = json.load(handle)
    if payload.get("schema_version") != 1:
        raise ValueError("Unsupported snapshot schema")
    games = []
    for game, team, season, date, players in payload["rosters"]:
        if years is None or years[0] <= season <= years[1]:
            games.append(GameRoster(game, team, season, date, tuple(players)))
    return TeammateNetwork(payload["players"], payload["teams"], games)
