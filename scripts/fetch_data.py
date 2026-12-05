"""Download NBA-derived game logs and publish a compact, auditable offline snapshot.

Run from the project root: python -m scripts.fetch_data
Only regular-season games (002 prefix) and positive-minute appearances count.
"""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import argparse
import gzip
import json
import urllib.request

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://basketball-data.billmill.org/nba/stats"


def fetch_season(season: int) -> tuple[list, dict, dict, list, list]:
    """Validate joins and return regular-season team-game appearances and provenance."""
    frames, provenance = {}, []
    for dataset in ("player_game_logs", "player_seasons", "team_seasons"):
        url = f"{BASE}/{dataset}/season={season}/data.parquet"
        request = urllib.request.Request(url, headers={"User-Agent": "SI507-TeammateAtlas/1.0"})
        with urllib.request.urlopen(request, timeout=90) as response:
            raw = response.read()
        frames[dataset] = pd.read_parquet(BytesIO(raw))
        provenance.append({"url": url, "sha256": sha256(raw).hexdigest(), "bytes": len(raw)})
    people = frames["player_seasons"].set_index("player_id")["name"].to_dict()
    teams = frames["team_seasons"]
    teams = teams[teams["is_nba"]].set_index("team_id")
    team_names = {str(key): {"name": row.full_name, "abbreviation": row.nba_abbrev}
                  for key, row in teams.iterrows()}
    logs = frames["player_game_logs"]
    logs = logs[logs["game_id"].str.startswith("002") & (logs["min"] > 0)].copy()
    if not set(logs["player_id"]) <= set(people):
        raise ValueError(f"Unresolved player in {season}")
    if not set(logs["team_id"]) <= set(team_names):
        raise ValueError(f"Unresolved NBA team in {season}")
    if logs.duplicated(["game_id", "team_id", "player_id"]).any():
        raise ValueError(f"Duplicate appearance in {season}")
    fields = ["pts", "reb", "ast", "stl", "blk"]
    if logs[fields].isna().any().any() or (logs[fields] < 0).any().any():
        raise ValueError(f"Missing or negative basic statistics in {season}")
    totals = []
    for (player, team), group in logs.groupby(["player_id", "team_id"], sort=True):
        sums = group[fields].sum()
        if any(float(sums[field]) != int(sums[field]) for field in fields):
            raise ValueError(f"Non-integral counting statistics in {season}")
        totals.append([str(player), str(team), season, len(group),
                       *(int(sums[field]) for field in fields)])
    records = []
    for (game, team), group in logs.groupby(["game_id", "team_id"], sort=True):
        if group["game_date"].nunique() != 1:
            raise ValueError(f"Conflicting game dates: {game}")
        records.append([str(game), str(team), season, str(group["game_date"].iloc[0]),
                        sorted(group["player_id"].astype(str).tolist())])
    used = set(logs["player_id"])
    print(f"{season - 1}-{str(season)[-2:]}: {len(logs):,} appearances, {len(records):,} team-games", flush=True)
    return records, {str(key): people[key] for key in sorted(used)}, team_names, provenance, totals


def main() -> None:
    """Write a complete snapshot atomically; failed downloads leave old data intact."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", type=int, default=1997, help="Season end year")
    parser.add_argument("--end", type=int, default=2025, help="Season end year")
    args = parser.parse_args()
    if not 1997 <= args.start <= args.end <= 2025:
        parser.error("Use completed seasons between 1997 and 2025")
    records, players, teams, sources, totals = [], {}, {}, [], []
    with ThreadPoolExecutor(max_workers=4) as pool:
        for games, people, clubs, provenance, season_totals in pool.map(fetch_season, range(args.start, args.end + 1)):
            records.extend(games)
            players.update(people)
            teams.update(clubs)
            sources.extend(provenance)
            totals.extend(season_totals)
    snapshot = {"schema_version": 1, "players": players, "teams": teams,
                "rosters": sorted(records, key=lambda row: (row[0], row[1])),
                "player_season_totals": totals}
    raw = gzip.compress(json.dumps(snapshot, ensure_ascii=False, separators=(",", ":")).encode(), mtime=0)
    target = ROOT / "data"
    target.mkdir(exist_ok=True)
    temporary = target / "snapshot.json.gz.part"
    temporary.write_bytes(raw)
    temporary.replace(target / "snapshot.json.gz")
    manifest = {"retrieved_utc": datetime.now(timezone.utc).isoformat(),
                "source_project": "https://github.com/llimllib/nba_data",
                "source_dictionary": "https://github.com/llimllib/nba_data/blob/main/docs/DATA_DICTIONARY.md",
                "season_end_years": [args.start, args.end], "players": len(players),
                "team_games": len(records), "appearances": sum(len(row[4]) for row in records),
                "snapshot_sha256": sha256(raw).hexdigest(), "files": sources}
    (target / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps({key: value for key, value in manifest.items() if key != "files"}, indent=2))


if __name__ == "__main__":
    main()
