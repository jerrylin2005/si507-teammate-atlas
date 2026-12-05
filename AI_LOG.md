# Model assistance log

## 2026-12-05 — Requirements and direction

Asked ChatGPT/Codex to read the course PDFs, explain deliverables, and compare
the three previously submitted NBA ideas. Kept the distinction between the
original rubric and later submission updates. The user selected the teammate
network with Streamlit after discussing the instructor's emphasis on UX.
No model-created dataset or invented repository link was accepted.

## 2026-12-05 — Implementation and evaluation

Asked Codex to start building the selected app. Kept a Python adjacency-set
graph, meaningful GameRoster / TeammateNetwork domain classes, three Streamlit
exploration modes, evidence-labelled paths, pytest tests, ingestion and timing
scripts, and repository documentation. Chose game-level positive-minute
appearances instead of season-level rosters because season overlap can create
false teammate links around trades. Used stable NBA IDs instead of names to
avoid merging different people. Kept an actual scan-based BFS alternative for
the comparison and an independent Floyd-Warshall oracle for correctness.

The agent retrieved real NBA-derived logs and identity lookup tables from
llimllib/nba_data; the snapshot and per-file hashes record provenance. Model
generated code is checked with algorithm, real-data integrity and interface
tests. Optional NBA CDN portraits have an initials fallback. The model does
not generate basketball facts at runtime. Remaining student responsibility:
review and understand the code and contracts, decide what to retain or change,
record later sessions here, and personally narrate the final demonstration.

Validation completed during this session: 13 pytest checks passed in the
project's isolated Python 3.12 environment; real-data comparison confirmed
equal distances for indexed and scan-based BFS at three dataset sizes.
Headless Chrome exercised all three tabs and produced desktop/mobile views
without JavaScript errors. Visual review prompted a clearer responsive title
and an image-loading change so initials remain visible while remote photos
load. Remote portraits are fetched server-side and cached in memory to handle
browser network restrictions; interface tests disable optional photos to stay
independent of external services. The video has not been recorded and no remote
repository was published.

## 2026-12-05 — Individual career teammate ranking

The user requested searching for a player to see their career teammate-count
rank. Added a searchable full-snapshot ranking panel to The connectors, with
the selected player's rank, distinct teammate count and ranking population.
Kept the existing leaderboard's name/ID tie-breaks. Used the full snapshot
independently of the sidebar era, and explicitly labelled incomplete career
coverage for players outside the available seasons. Added a rank consistency
test and interface checks that the result remains unchanged by era filtering.

## 2026-12-05 — Live cache correction

The user reported ranking_position missing on the running app's cached graph.
Fresh-process tests had passed, but the long-lived Streamlit service retained
an object created before the method was added. Stopped that service, keyed the
graph cache on domain/loader source and manifest hashes as well as era, and
restarted the app. This corrects the live deployment gap in the earlier checks.

## 2026-12-05 — Clickable career profiles and five-stat averages

The user requested clickable players with career teams and five basic per-game
statistics. Added native Streamlit player-name popovers to connection cards,
a leaderboard row-selection dialog, and the same profile in the player tab.
Extended reproducible ingestion to sum PTS/REB/AST/STL/BLK by player/team/season
from real game logs. Kept game-weighted totals divided by appearances instead
of equally averaging seasons. Explicitly labelled the snapshot's limited career
coverage and team-history gaps. Added tests for weighting, missing profiles,
duplicates, return visits, source appearance counts and profile UI elements.

## 2026-12-05 — December 8 check-in preparation

The user chose target grade A and requested preparing the repository, check-in
PDF and Canvas submission. Asked Codex to organize the existing working
prototype, publish its source/data/docs, and draft the three required PDF
sections using actual terminal evidence. Kept an explicit A target and a
remaining-work statement instead of claiming a finished final submission.
The PDF records AI-assisted progress and points to the repository AI log.
