# Teammate Atlas: system contract

## 1. What the system claims to do

Given the bundled NBA appearance snapshot and an inclusive range of season end
years, build an undirected unweighted graph. A node is an NBA player ID with
at least one positive-minute regular-season appearance in the range. An edge
exists exactly when both IDs appear for the same team in at least one included
game. An edge need not mean overlapping court time.

The interface supports (1) minimum-hop connection finding, (2) player career /
teammate exploration and (3) distinct-teammate rankings. Name search ignores
case, accents and punctuation. Identity always uses IDs, and selectors display
IDs to disambiguate identical names. Rank by descending degree, then name,
then ID; shared-game rankings sort by descending shared-game count, name, ID.

`shortest_path(a,b)` returns an ID list from a to b with the fewest edges, `[a]`
for a self-query, `None` when disconnected, and raises `KeyError` when either ID
is absent. Equal-length paths may differ between executions. Every returned
edge has team-season counts and an actual witness game ID/date. Era selection
filters games **before** constructing any edges or player profiles.

The connectors tab also provides a searchable individual career-rank panel.
This panel always uses the full snapshot, independent of the sidebar era.
Its one-based position exactly matches ranking all full-snapshot players by
descending degree, name and ID. It displays the count and population, with a
warning that careers outside the snapshot are incomplete. The individual
ranking_position query counts ordering keys preceding the player in O(V)
time and O(1) auxiliary space; it does not sort the entire population.

The graph covers 1996-97 to 2024-25 in the supplied dataset, not all NBA history.
No guarantee is made about source completeness, off-court relationships,
simultaneous court time, causal influence, talent, playoff relationships or
chronologically traversable chains. A path may combine edges from different
eras in any time order. Displayed photos are optional and outside the analysis
contract. The app performs no LLM inference and needs no API key.

## 2. Data contract

Clickable connection-card names open career popovers; selectable leaderboard
rows open a dialog. The player tab also displays the same career profile.
Profiles show franchise history (first/last included season, allowing gaps),
games and PTS/REB/AST/STL/BLK averages from all included seasons, independent of
the era filter. Five-stat season totals come from the same positive-minute
regular-season logs as graph edges. Per-game values equal total counts / total
appearances, not the mean of season averages. Missing profiles display an
unavailable message. Coverage limitations are shown beside every profile.
CareerProfiles indexes validated totals by player; each profile query takes
O(S) aggregation work plus O(F log F) franchise-history sorting, where S is
that player's team-season rows and F their franchises. Storage is O(T) for
all T player/team/season totals.

Three real upstream tables are meaningfully joined by NBA IDs for each season:

| Dataset | Fields used | Transformation and assumptions |
|---|---|---|
| player_game_logs | game_id, player_id, team_id, game_date, min, pts, reb, ast, stl, blk | Keep 002 regular-season IDs and min > 0; group by game/team for edges and player/team/season for stat totals. Reject missing/negative counts. Assume minutes, dates and box-score counts faithfully describe the source appearances. |
| player_seasons | player_id, name | Resolve every included player; most recent included lookup name wins; distinct IDs never merge by name. |
| team_seasons | team_id, full_name, nba_abbrev, is_nba | Require each included team to be an NBA franchise; most recent included name wins. Franchise IDs follow relocations. |

Origin: NBA.com via https://github.com/llimllib/nba_data.
Exact URLs and raw-file checksums: `data/manifest.json`. Fetch command and
format: `data/README.md`. Season 2025 means 2024-25. Fetching rejects duplicate
(game_id, team_id, player_id), missing identity joins and conflicting game dates.
The bundled compact snapshot has one unique (game_id, team_id) roster per row.
GameRoster validates regular-season IDs, distinct nonempty players and an ISO
date; the graph rejects duplicate team-games and unresolved player/team IDs.
JSON syntax, declared schema and the expected field layout must be valid;
corrupt data fails loudly rather than silently inventing records.

The integration tests check the snapshot checksum, manifest counts and every
edge's witness. They verify consistency with the bundled data, not independent
agreement with every NBA.com box score. Positive-minute filtering deliberately
omits zero-minute / DNP entries. Shared appearances for one edge are counted
once per team-game and aggregated by franchise and season. Headshots use
`https://cdn.nba.com/headshots/nba/latest/260x190/{player_id}.png`; missing images
fall back to initials and never affect results. No images are bundled.

## 3. Data structure and algorithm decision

Choose a dictionary of adjacency sets indexed by player ID, with a separate
canonical unordered edge dictionary of team-season evidence. Build edges by
enumerating the distinct player pairs in each team-game roster. Use deque BFS
with one parent per discovered node to find minimum-hop paths. Use set
intersection for common teammates. This choice avoids rescanning games during
interactive queries. A plain adjacency dictionary **is** a graph representation;
we do not claim that a graph library is needed.

Straightforward implemented alternative: BFS that discovers each visited
player's neighbors by scanning all raw team-game rosters. Both are correct on
the same data and return equal minimum distances. The difference is repeated
work, not a correctness claim against dictionaries. See
`TeammateNetwork.scanned_shortest_path` and `docs/benchmark.csv`.

Let V = players, E = distinct edges, A = appearance records, R = team-games,
P = sum over rosters of choose(roster_size,2), C = edge/team/season contexts,
and d = number of neighbors of a queried player. Hash-table operations are
expected constant time. Name lengths are bounded in this dataset.

| Operation | Indexed graph | Raw-roster alternative |
|---|---|---|
| Load / preprocessing | O(A + P) expected time, O(A + V + E + C) storage including retained rosters | O(A) load/storage |
| Minimum-hop path | O(V + E) time, O(V) auxiliary space | O(V*A + V²) time including reference path copies, O(V²) auxiliary space in reference implementation |
| Direct teammate membership | O(1) expected | O(A) scan |
| Unique teammate count for one player | O(1) after build | O(A) scan to collect a set |
| All degree rankings | O(V log V) time, O(V) temporary space | O(V*A + V log V) with one scan per player |
| Common teammates | O(min(d1,d2)) intersection + O(k log k) sorting matches | O(A + k log k) if both neighbor sets collected in one scan |
| Edge evidence query | O(1) lookup + O(c log c) sorting c contexts | O(A) scan + O(c log c) sorting |
| Name search | O(V) normalization/filter + O(m log m) sorting matches | Same |

The per-roster sorting during build adds sum O(roster_size log roster_size),
bounded by O(A + P); roster sizes are small. BFS work is independent of shared
game count once adjacency is built. Graph preprocessing takes more memory/time
than a raw scan and may not pay off for one trivial direct query. Repeated
interactive queries benefit most. Era changes rebuild and cache up to four
graphs. This cache is a memory tradeoff, not an unlimited scalability claim.

`python -m scripts.benchmark` measures real growing eras (through 2004, 2010,
2025), construction time and the median of three Michael Jordan → LeBron James
queries for both methods; it checks distance agreement. Timings depend on
machine, traversal order and query pair. These observations do not prove an
asymptotic bound or that a naive approach cannot run at this dataset size.

Measured on Windows / Python 3.12.4 during development (milliseconds are query
medians; construction is seconds):

| End year | Players | Edges | Build (s) | Indexed BFS (ms) | Scanned BFS (ms) |
|---|---:|---:|---:|---:|---:|
| 2004 | 937 | 20,615 | 0.8582 | 2.9555 | 2,273.3931 |
| 2010 | 1,356 | 36,019 | 1.4974 | 4.4315 | 2,816.8832 |
| 2025 | 2,756 | 89,172 | 2.9775 | 2.0704 | 5,746.0698 |

Indexed query time need not grow monotonically: the particular reachable
subgraph and early discovery of the target affect work. The 2004 query takes
three hops, whereas later eras provide a two-hop connection. Do not interpret
these rows as a controlled worst-case experiment or a promise of identical
paths/timings on another machine.

## 4. Falsification line

If shortest_path returns a path containing an edge with no same-team game witness, returns a hop count different from an independent all-pairs minimum-distance oracle, or reports disconnection for a reachable pair, the shortest-connection contract is broken.

The executable check is
`tests/test_network.py::test_falsification_shortest_path_against_independent_oracle`:
fixed-seed small graphs including isolates and cycles are checked for every
ordered pair against Floyd-Warshall distances derived directly from input
edges. A separate long-branch fixture catches DFS mistaken for shortest-path
search. `tests/test_data.py` checks all real edge witnesses. Synthetic fixtures
are for testing algorithmic properties only; the app's analysis uses real data.
