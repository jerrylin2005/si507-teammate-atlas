"""Teammate Atlas: three ways to explore verified NBA teammate connections."""

from html import escape
from hashlib import sha256
import base64
import json
import random
import time
import urllib.request
from urllib.error import URLError

import altair as alt
import pandas as pd
import streamlit as st

from teammate.data import ROOT, load_network
from teammate.profiles import load_profiles

st.set_page_config(page_title="Teammate Atlas | NBA connections", page_icon="🏀", layout="wide")

GRAPH_REVISION = sha256((ROOT / "teammate" / "network.py").read_bytes()
                        + (ROOT / "teammate" / "data.py").read_bytes()
                        + (ROOT / "teammate" / "profiles.py").read_bytes()
                        + (ROOT / "data" / "manifest.json").read_bytes()).hexdigest()


@st.cache_resource(max_entries=4, show_spinner="Connecting the league. Building your game-backed graph…")
def get_network(first: int, last: int, revision: str):
    """Cache graphs by era AND model/data revision so code updates discard old objects."""
    return load_network(years=(first, last))


@st.cache_resource(max_entries=2, show_spinner=False)
def get_profiles(revision: str):
    """Invalidate statistics together with the graph's data revision."""
    return load_profiles(ROOT / "data" / "snapshot.json.gz")


def season_label(year: int) -> str:
    """Format a season end year for people."""
    return f"{year - 1}–{str(year)[-2:]}"


@st.cache_data(ttl=86400, max_entries=256, show_spinner=False)
def headshot(player: str) -> str:
    """Fetch optional portraits server-side so browser network restrictions are harmless."""
    if not player.isdigit():
        return ""
    url = f"https://cdn.nba.com/headshots/nba/latest/260x190/{player}.png"
    try:
        with urllib.request.urlopen(url, timeout=3) as response:
            if response.headers.get_content_type() != "image/png":
                return ""
            raw = response.read(1024 * 1024)
        return "data:image/png;base64," + base64.b64encode(raw).decode("ascii")
    except (URLError, TimeoutError, OSError):
        return ""


def path_cards(network, path: list[str], photos: bool) -> None:
    """Render native cards with clickable player-name popovers and game evidence."""
    columns = st.columns([value for i in range(len(path)) for value in ([1.5, 0.9] if i < len(path)-1 else [1.5])])
    for index, player in enumerate(path):
        name = network.names[player]
        with columns[index * 2].container(border=True):
            source = headshot(player) if photos else ""
            if source:
                st.image(base64.b64decode(source.split(",", 1)[1]), width="stretch")
            else:
                initials = escape("".join(word[0] for word in name.split()[:2]))
                st.markdown(f'<div style="background:#f0ede6;border-radius:12px;text-align:center;padding:24px;font-size:32px;color:#9c8f7e">{initials}</div>', unsafe_allow_html=True)
            st.caption("START" if index == 0 else "FINISH" if index == len(path)-1 else "THE CONNECTION")
            with st.popover(name, use_container_width=True):
                render_career_profile(player)
            st.caption(f"{len(network.adjacency[player]):,} direct connections · Click name for career")
        if index < len(path) - 1:
            evidence = network.shared_games(player, path[index + 1])
            best = evidence[0]
            club = network.teams[best.team_id]["abbreviation"]
            with columns[index * 2 + 1]:
                st.markdown('<div style="padding-top:64px;text-align:center;font-size:34px;color:#e65b32">→</div>', unsafe_allow_html=True)
                st.caption(f"{club} · {season_label(best.season)}")
                st.caption(f"{best.games} shared games")


def render_career_profile(player: str) -> None:
    """Show all-snapshot teams and correctly game-weighted five-stat averages."""
    st.markdown(f"### {career_network.names[player]}")
    st.caption("CAREER PROFILE · REGULAR SEASON")
    if player not in profiles.rows:
        st.info("Career statistics are unavailable in this snapshot. Refresh data with python -m scripts.fetch_data.")
        return
    averages = profiles.per_game(player)
    cells = st.columns(5)
    for cell, (stat, value) in zip(cells, averages.items()):
        cell.metric(stat, f"{value:.1f}")
    games = sum(row.games for row in profiles.rows[player])
    st.caption(f"Per game over {games:,} included appearances · PTS points / REB rebounds / AST assists / STL steals / BLK blocks.")
    st.markdown("**Teams played for**")
    st.dataframe(pd.DataFrame([{"Team": career_network.teams[team]["name"],
                               "First season": season_label(first_year), "Last season": season_label(last_year),
                               "Games": count}
                              for team, first_year, last_year, count in profiles.teams_played(player)]),
                 hide_index=True, width="stretch")
    st.caption(f"Based on {season_label(minimum)} through {season_label(maximum)} only, independent of the era filter. "
               "Earlier/later career seasons are not included. First/last seasons can span gaps or return visits; team names use current snapshot labels.")


@st.dialog("Player career", width="large")
def show_career_dialog(player: str) -> None:
    """Open the same career details from a selectable leaderboard row."""
    render_career_profile(player)


st.markdown("""<style>
    .block-container{padding-top:2.8rem;padding-bottom:3rem;max-width:1350px}
    h1{font-size:clamp(2.4rem,4vw,3.8rem)!important;letter-spacing:-2px;line-height:1.08!important;font-weight:800!important}
    h2,h3{letter-spacing:-.6px} [data-testid="stMetricValue"]{font-size:1.65rem}
    [data-testid="stMetricLabel"]{color:#6b777c}
    [data-testid="stSidebar"]{border-right:1px solid #e3ded5}
    button[data-baseweb="tab"]{font-size:16px;padding:12px 22px}
    .eyebrow{font-size:11px;letter-spacing:3px;font-weight:700;color:#c45737;margin-bottom:15px}
    .intro{max-width:700px;font-size:18px;line-height:1.6;color:#627078;margin-bottom:25px}
    .answer{background:#193b42;color:#fff;border-radius:16px;padding:22px 28px;margin:18px 0 0}
    .answer strong{color:#ffae86;font-size:29px}.answer p{margin:8px 0 0;color:#d4e2e0;font-size:14px}
    </style>""", unsafe_allow_html=True)

snapshot = ROOT / "data" / "snapshot.json.gz"
if not snapshot.exists():
    st.error("The data snapshot is missing. Run `python -m scripts.fetch_data` from the project folder, then refresh.")
    st.stop()
manifest = json.loads((ROOT / "data" / "manifest.json").read_text(encoding="utf-8"))
minimum, maximum = manifest["season_end_years"]

with st.sidebar:
    st.markdown("### 🏀 TEAMMATE ATLAS")
    st.caption("FOLLOW THE CONNECTIONS")
    st.divider()
    st.markdown("#### Choose your era")
    first, last = st.slider("Season end years", minimum, maximum, (minimum, maximum), key="era")
    st.caption(f"{season_label(first)} → {season_label(last)} · Regular season only")
    photos = st.toggle("Show player photos", value=True, key="photos")
    st.caption("Photos load from NBA.com. Initials work offline.")
    st.divider()
    st.markdown("#### What counts as a connection?")
    st.write("Two players both logged positive minutes for the same team in the same regular-season game.")
    st.caption("Shared game does not mean shared court time. Connections can cross eras; a path is not a chronological journey.")
    st.markdown("[Data source ↗](https://github.com/llimllib/nba_data)")
    st.caption("NBA game logs, mirrored by Bill Mill. Bundled snapshot; no live data requests.")

network = get_network(first, last, GRAPH_REVISION)
career_network = get_network(minimum, maximum, GRAPH_REVISION)
profiles = get_profiles(GRAPH_REVISION)
if not network.names:
    st.warning("No appearances in this era. Choose another range.")
    st.stop()
ordered = network.search("")
label = lambda player: f"{network.names[player]} · #{player}"

st.markdown('<div class="eyebrow">THE LEAGUE IS SMALLER THAN YOU THINK</div>', unsafe_allow_html=True)
st.title("Find your NBA connection.")
st.markdown('<div class="intro">From a familiar face to an unexpected link. Follow the games that connect NBA players, one teammate at a time.</div>', unsafe_allow_html=True)
metrics = st.columns(4)
metrics[0].metric("PLAYERS IN THIS ERA", f"{len(network.names):,}")
metrics[1].metric("VERIFIED CONNECTIONS", f"{len(network.evidence):,}")
metrics[2].metric("SEASONS", str(last - first + 1))
metrics[3].metric("REGULAR-SEASON GAMES", f"{len({r.game_id for r in network.rosters}):,}")
st.divider()
chain_tab, profile_tab, ranking_tab = st.tabs(["01  Find a connection", "02  Explore a player", "03  The connectors"])

with chain_tab:
    st.subheader("How close are your two players?")
    st.caption("Type inside either player selector to search. Every step comes with a real game as evidence.")
    presets = {"Curry → Jordan": ("201939", "893"), "LeBron → Jokić": ("2544", "203999"),
               "Kobe → Dončić": ("977", "1629029")}
    buttons = st.columns(4)
    for column, (title, pair) in zip(buttons, presets.items()):
        if column.button(title, disabled=not all(p in network.names for p in pair), use_container_width=True):
            st.session_state["start"], st.session_state["end"] = pair
    if buttons[3].button("↻ Surprise me", use_container_width=True):
        if len(ordered) > 1:
            st.session_state["start"], st.session_state["end"] = random.sample(ordered, 2)
    for key, default in (("start", "201939"), ("end", "893")):
        if st.session_state.get(key) not in network.names:
            st.session_state[key] = default if default in network.names else ordered[0]
    left, right = st.columns(2)
    start = left.selectbox("Start with", ordered, format_func=label, key="start")
    end = right.selectbox("Connect to", ordered, format_func=label, key="end")
    before = time.perf_counter()
    path = network.shortest_path(start, end)
    elapsed = (time.perf_counter() - before) * 1000
    if path is None:
        st.info("No connection found in this era. Try expanding the season range. This does not prove the players were never connected outside this data.")
    elif len(path) == 1:
        st.success("Same player, zero steps. Choose a second player to find a teammate chain.")
    else:
        hops = len(path) - 1
        total_games = sum(sum(e.games for e in network.shared_games(a, b)) for a, b in zip(path, path[1:]))
        st.markdown(f'<div class="answer"><strong>{hops} teammate step{"s" if hops != 1 else ""} apart.</strong>'
                    f'<p>A shortest connection · {total_games:,} shared-game appearances across these links · BFS in {elapsed:.2f} ms</p></div>', unsafe_allow_html=True)
        path_cards(network, path, photos)
        st.caption("Click a player's name to open their career profile. Each bridge highlights the team-season with the most shared games. Other equally short paths may exist.")
        with st.expander("Open the evidence for every step"):
            for a, b in zip(path, path[1:]):
                st.markdown(f"**{network.names[a]} ↔ {network.names[b]}**")
                st.dataframe(pd.DataFrame([{"Team": network.teams[e.team_id]["name"],
                                           "Season": season_label(e.season), "Shared games": e.games,
                                           "Witness date": e.sample_date, "Witness game ID": e.sample_game}
                                          for e in network.shared_games(a, b)]), hide_index=True, use_container_width=True)
        common = network.common_teammates(start, end)
        if common:
            st.markdown(f"**Another way in: {len(common):,} mutual connections**")
            st.write(" · ".join(network.names[p] for p in common[:12]) + (" …" if len(common) > 12 else ""))
    with st.expander("Why this path is shortest"):
        st.write("Breadth-first search explores direct teammates first, then teammates of teammates, one layer at a time. Every edge costs one step, so the first arrival uses the fewest steps. Shared-game counts are evidence, not path weights.")
        st.caption("The graph is built once per era. Searching raw game rosters again for every visited player would return the same minimum distance, with much more repeated work.")

with profile_tab:
    st.subheader("Every career leaves a trail.")
    player = st.selectbox("Explore a player", ordered, index=ordered.index("2544") if "2544" in ordered else 0,
                          format_func=label, key="profile")
    with st.expander("Career teams & five-stat averages", expanded=True):
        render_career_profile(player)
    st.markdown("#### Within your selected era")
    career = network.careers[player]
    values = st.columns(3)
    values[0].metric("UNIQUE TEAMMATES", len(network.adjacency[player]))
    values[1].metric("FRANCHISES IN ERA", len({team for team, _ in career}))
    values[2].metric("APPEARANCES IN ERA", sum(career.values()))
    st.caption("These are counts within the selected era, not necessarily full-career totals. A franchise ID follows relocations.")
    st.markdown("#### Career stops")
    st.dataframe(pd.DataFrame([{"Season": season_label(year), "Team": network.teams[team]["name"], "Games played": games}
                              for (team, year), games in sorted(career.items(), key=lambda item: item[0][1], reverse=True)]),
                 hide_index=True, use_container_width=True)
    st.markdown("#### Familiar faces, ranked by games together")
    query = st.text_input("Filter this player's teammates", placeholder="Try a name…")
    matches = set(network.search(query))
    peers = sorted(network.adjacency[player] & matches,
                   key=lambda p: (-sum(e.games for e in network.shared_games(player, p)), network.names[p], p))
    if not peers:
        st.info("No teammates match this search in the selected era.")
    else:
        st.dataframe(pd.DataFrame([{"Teammate": network.names[p], "NBA ID": p,
                                   "Shared games": sum(e.games for e in network.shared_games(player, p)),
                                   "Shared team-seasons": len(network.shared_games(player, p))} for p in peers]),
                     hide_index=True, use_container_width=True)

with ranking_tab:
    st.subheader("Where does your player rank?")
    st.caption("Search a player to see their total distinct teammates and rank across the full snapshot, independent of the sidebar era.")
    career_network = get_network(minimum, maximum, GRAPH_REVISION)
    career_players = career_network.search("")
    ranked_player = st.selectbox("Search a player's career teammate rank", career_players,
                                index=career_players.index("2544") if "2544" in career_players else 0,
                                format_func=lambda p: f"{career_network.names[p]} · #{p}", key="career_rank")
    with st.popover(f"View career · {career_network.names[ranked_player]}"):
        render_career_profile(ranked_player)
    position = career_network.ranking_position(ranked_player)
    rank_metrics = st.columns(3)
    rank_metrics[0].metric("CAREER TEAMMATE RANK · IN DATASET", f"#{position:,}")
    rank_metrics[1].metric("DISTINCT TEAMMATES · FULL SNAPSHOT", f"{len(career_network.adjacency[ranked_player]):,}")
    rank_metrics[2].metric("PLAYERS RANKED", f"{len(career_network.names):,}")
    st.caption(f"Coverage: {season_label(minimum)} through {season_label(maximum)}, regular season only. "
               "Career totals may be incomplete for players whose careers extend beyond this range. "
               "Equal teammate counts are ordered by name, then NBA ID, just like the leaderboard.")
    st.divider()
    st.subheader("Meet the league's connectors.")
    st.write("Who brings the most players within one step? These are the players with the most distinct, game-backed teammates in your selected era.")
    count = st.select_slider("Players to show", options=[10, 25, 50, 100], value=25)
    leaders = network.ranking(count)
    table = pd.DataFrame([{"Rank": index + 1, "Player": network.names[p], "NBA ID": p,
                           "Unique teammates": len(network.adjacency[p]),
                           "Franchises": len({team for team, _ in network.careers[p]}),
                           "Seasons in era": len({year for _, year in network.careers[p]})}
                          for index, p in enumerate(leaders)])
    chart = alt.Chart(table.head(10)).mark_bar(color="#e65b32", cornerRadiusEnd=3).encode(
        x=alt.X("Unique teammates:Q", title="Distinct teammates"),
        y=alt.Y("Player:N", sort="-x", title=None),
        tooltip=["Player", "Unique teammates", "Franchises", "Seasons in era"])
    st.altair_chart(chart, use_container_width=True)
    st.caption("Click a leaderboard row to open that player's career teams and five-stat averages.")
    selected = st.dataframe(table, hide_index=True, width="stretch", on_select="rerun",
                            selection_mode="single-row", key="leaderboard")
    if selected.selection.rows and 0 <= selected.selection.rows[0] < len(leaders):
        show_career_dialog(leaders[selected.selection.rows[0]])
    st.caption("Degree counts distinct people once. It reflects longevity and movement as well as opportunity; it does not measure talent, influence, or betweenness centrality. Ties are ordered by name, then NBA ID.")

st.divider()
st.caption(f"TEAMMATE ATLAS · SI 507 · {season_label(first)}–{season_label(last)} · Regular-season appearances only. "
           "Player photos © NBA and respective rights holders. This educational project is not affiliated with the NBA.")
