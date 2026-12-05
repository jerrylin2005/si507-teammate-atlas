"""Measure build cost and both real-data shortest-path implementations.

Run: python -m scripts.benchmark. Outputs reproducible observations, not a
guarantee of absolute timings. Scanned BFS includes path-copy overhead.
"""

from pathlib import Path
import csv
import platform
from statistics import median
import time

from teammate.data import ROOT, load_network


def main() -> None:
    """Time three repeated queries per era and assert agreement on path distance."""
    rows = []
    for last in (2004, 2010, 2025):
        before = time.perf_counter()
        network = load_network(years=(1997, last))
        build = time.perf_counter() - before
        durations = {}
        answers = {}
        for method in ("shortest_path", "scanned_shortest_path"):
            values = []
            for _ in range(3):
                before = time.perf_counter()
                path = getattr(network, method)("893", "2544")
                values.append((time.perf_counter() - before) * 1000)
                answers[method] = None if path is None else len(path) - 1
            durations[method] = median(values)
        assert answers["shortest_path"] == answers["scanned_shortest_path"]
        row = {"season_end": last, "players": len(network.names), "edges": len(network.evidence),
               "appearances": sum(len(r.players) for r in network.rosters),
               "build_seconds": round(build, 4), "indexed_bfs_ms": round(durations["shortest_path"], 4),
               "scanned_bfs_ms": round(durations["scanned_shortest_path"], 4),
               "hops": answers["shortest_path"], "python": platform.python_version(),
               "platform": platform.system()}
        rows.append(row)
        print(row, flush=True)
    output = ROOT / "docs" / "benchmark.csv"
    output.parent.mkdir(exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
