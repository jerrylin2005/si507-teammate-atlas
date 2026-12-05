# Data provenance and snapshot format

Source project: https://github.com/llimllib/nba_data

Dictionary: https://github.com/llimllib/nba_data/blob/main/docs/DATA_DICTIONARY.md

The source mirrors stats.nba.com. For every end year 1997 through 2025 we use:

`https://basketball-data.billmill.org/nba/stats/{dataset}/season={year}/data.parquet`

- `player_game_logs`: `game_id`, `team_id`, `player_id`, `game_date`, `min`,
  `pts`, `reb`, `ast`, `stl`, `blk`.
- `player_seasons`: `player_id`, `name`.
- `team_seasons`: `team_id`, `full_name`, `nba_abbrev`, `is_nba`.

`manifest.json` records retrieval time, URLs, byte counts, SHA-256 checksums for
all 87 raw files, and the compact snapshot checksum. The upstream files are not
bundled. `snapshot.json.gz` bundles the transformed real data so the instructor
can run the app offline without scraping or authenticating.

The JSON has schema_version 1, a `players` ID-to-name dictionary, a `teams`
ID-to-name/abbreviation dictionary, and `rosters`, a list of compact rows:

`[game_id, team_id, season_end_year, ISO_date, [player_ids]]`

Each row is one team-game. Filtering requires `game_id` starting with `002`
(regular season) and strictly positive minutes. Duplicate player appearances,
unresolved identity joins and conflicting dates fail ingestion. Player names
and team labels use the latest included lookup row. Historical team branding
is therefore not guaranteed. The ID stays stable across name changes and team
relocations. We do not assert that the mirror has perfect source completeness.
Missing games could remove edges; missing positive-minute appearances could
reduce shared-game counts. We do not infer co-roster time from season totals.

The snapshot also includes `player_season_totals` rows:
`[player_id, team_id, season_end_year, games, pts, reb, ast, stl, blk]`.
These aggregate the exact same filtered appearances; missing/negative counting
stats fail ingestion. Profile averages sum each counting stat and divide by
total included games, rather than averaging season means. Team history groups
by franchise and lists first/last included seasons; gaps are possible. No
additional network request is needed to view profiles.
