"""Print a reproducible terminal check-in from the bundled real dataset."""

from teammate.data import load_network


def main() -> None:
    """Report graph size and one actual shortest connection."""
    network = load_network()
    print(f"Loaded {len(network.names):,} players and {len(network.evidence):,} verified connections.")
    print(f"Read {len(network.rosters):,} team-games from the bundled snapshot.")
    if "201939" in network.names and "893" in network.names:
        path = network.shortest_path("201939", "893")
        if path:
            print(f"Curry to Jordan ({len(path) - 1} steps): " + " -> ".join(network.names[p] for p in path))


if __name__ == "__main__":
    main()
