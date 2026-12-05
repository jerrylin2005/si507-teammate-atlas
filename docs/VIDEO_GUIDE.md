# Recording outline (3–5 minutes)

Record the real app and terminal with readable text. No slides are required.
This is a guide, not a claim that the video has been recorded.

1. **0:00–1:40 — System running.** Start Streamlit. Show Curry → Jordan,
   open a game witness, and explain what one edge means. Use Explore a player
   to inspect career stops and shared-game rankings. Show The connectors and
   change the era. Explain that this is regular-season game evidence, not
   guaranteed simultaneous court time.
2. **1:40–2:40 — DS&A decision.** Show adjacency sets and BFS. Compare against
   scanning every raw roster at each visited player. Open `docs/benchmark.csv`
   and discuss a measured size/query where indexing saves repeated work,
   including preprocessing cost. Explain O(V+E) search versus O(V*A) neighbor
   discovery work in the scan alternative (plus its path-copy overhead).
3. **2:40–3:40 — Falsification.** Read the falsification line in SPEC.md.
   Open the independent oracle test, explain that a valid but longer path
   still fails, and run:

   ```powershell
   .\.venv\Scripts\python.exe -m pytest tests/test_network.py::test_falsification_shortest_path_against_independent_oracle -v
   ```

4. **3:40–4:10 — One limitation.** The bundled era excludes earlier / later
   seasons and playoffs. No path within this snapshot is not evidence of no
   connection across all NBA history. Source completeness is not independently
   audited against every box score.

Before recording, personally review the implementation, choose examples you
understand, and use your own words. Submit your narrated video plus your actual
repository link on Canvas. Do not substitute this outline for the video.
