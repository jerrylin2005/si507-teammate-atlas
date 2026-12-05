# Teammate Atlas

A Streamlit app for exploring NBA teammate connections backed by **same-team,
same-game appearances**, not season-level roster guesses. Built for SI 507.

## December 8 check-in

**Target grade: A.** This is a working prototype, with continued UX refinement
and final reproducibility / contract review planned before the final submission.
The target is Strong in source/structure, contract/specification, evaluation,
and user experience; timing evidence is also included without claiming that
naive approaches cannot run on this dataset. A target grade is a plan, not a
claim that the final rubric has already been satisfied.

## Run locally

Python **3.11 or 3.12** is recommended. Run these commands from this folder.
The real-data snapshot is included; an API key and network access are not needed
for queries. Optional headshots load from NBA.com and fall back to initials.

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app.py
```

macOS / Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pytest -q
.venv/bin/python -m streamlit run app.py
```

Open the local URL printed by Streamlit (normally http://localhost:8501).
Stop with Ctrl+C. If another app uses 8501, add `--server.port 8502`.

## Three ways to explore

1. **Find a connection.** Search two player selectors, try a preset or random
   pair, and inspect a minimum-hop chain with game evidence for every link.
   Click a player's name on a connection card to open their career details.
2. **Explore a player.** Browse career stops within the era, search teammates,
   and compare shared-game counts.
3. **The connectors.** Rank players by distinct teammates, with a top-ten chart
   and franchise / season context. Change the sidebar era to recompute all modes.
   A separate player-search panel shows full-snapshot career teammate count and
   rank, independent of the era filter. Ties use name then ID; careers extending
   outside the snapshot are only partially covered.
   Click a leaderboard row to open a player dialog. Career details show teams,
   first/last included seasons, games, and PTS/REB/AST/STL/BLK per game. These
   averages use summed counts divided by summed appearances across the entire
   snapshot, independently of the sidebar filter. Earlier/later career years
   are not included. The player-exploration tab also shows the same profile.

The bundled snapshot spans **1996-97 through 2024-25**. No preseason, playoffs,
All-Star appearances or zero-minute records are included. A connection means
both players logged positive minutes for the same team in a single game; it
does not guarantee they were on the floor at the same time. Degree is not a
measure of talent. Names can change; NBA player IDs remain the identity key.

## Reproduce the data

With dependencies installed, run (substitute the environment's Python command):

```powershell
.\.venv\Scripts\python.exe -m scripts.fetch_data
```

This downloads three Parquet tables for each season from
[Bill Mill's NBA data mirror](https://github.com/llimllib/nba_data): game logs,
player identities, and team identities. It filters and joins these real tables,
then writes `data/snapshot.json.gz` and a URL / SHA-256 manifest. Requires network
access; it is **not** called on app startup. To intentionally build a smaller
snapshot, use `--start 2010 --end 2025` (season **end** years); this replaces the
bundled snapshot and manifest. The full snapshot is the submission dataset.
See `data/README.md` and `SPEC.md` for provenance, cleaning and limitations.

## Verify algorithms and scale

```powershell
.\.venv\Scripts\python.exe -m teammate
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pytest tests/test_network.py::test_falsification_shortest_path_against_independent_oracle -v
.\.venv\Scripts\python.exe -m scripts.benchmark
```

The benchmark writes `docs/benchmark.csv`: graph construction and median of
three queries on growing real datasets, comparing indexed BFS with BFS that
rescans raw team-game rosters. Equal path lengths are checked. Timing depends
on the machine and graph traversal order; a single query does not need to
amortize the preprocessing cost. Tests also check all real edge witnesses,
snapshot integrity, duplicate / missing IDs, traded-player false links,
disconnected graphs, same-player queries, and actual Streamlit interactions.

## Repository guide

- `app.py`: Streamlit presentation and interaction.
- `teammate/network.py`: domain classes, graph, BFS and scan-based alternative.
- `teammate/data.py`: validated offline snapshot loading and era selection.
- `scripts/fetch_data.py`: reproducible real data ingestion.
- `scripts/benchmark.py`: real-data timing comparison.
- `tests/`: algorithm, dataset and interface checks.
- `SPEC.md`: system contract, complexity and falsification condition.
- `AI_LOG.md`: model-assisted development record.
- `docs/VIDEO_GUIDE.md`: the required 3-5 minute demonstration outline.

Before submission, copy/clone into a fresh folder, create a fresh environment,
follow the commands above and confirm all tests pass and the interface starts.
Submit the repository link and your own narrated recording on Canvas.

## Attribution

Source statistics originate with NBA.com and are mirrored by
[llimllib/nba_data](https://github.com/llimllib/nba_data).
Player photos are optional remote images from the NBA CDN, not redistributed
assets. This is an educational project and is not affiliated with the NBA.
Source access does not confer ownership of NBA data or photographs.
