import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
import time

from university_bus_system import (
    get_connection, initialize_database,
    generate_students, build_graph, dijkstra,
    analyze_demand, student_travel_analysis,
    greedy_bus_schedule, fcfs_boarding_simulation,
    get_parking_status, allocate_nearest_parking,
    release_parking, reset_parking,
    benchmark, get_stop_coords,
)

# ─────────────────────────────────────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="UniRoute · Dehradun",
    page_icon="🚌",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─────────────────────────────────────────────────────────────────────────────
# GLOBAL CSS  — deep navy + amber accent, Syne + DM Sans
# ─────────────────────────────────────────────────────────────────────────────

st.markdown("""
<link href="https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Sans:wght@300;400;500&display=swap" rel="stylesheet">
<style>

/* ── root palette ── */
:root {
    --bg:       #0a0e1a;
    --surface:  #111827;
    --card:     #161f30;
    --border:   #1e2d45;
    --amber:    #f59e0b;
    --amber2:   #fbbf24;
    --teal:     #14b8a6;
    --rose:     #f43f5e;
    --blue:     #3b82f6;
    --text:     #e2e8f0;
    --muted:    #64748b;
}

/* ── global resets ── */
html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
    color: var(--text);
}
.stApp { background: var(--bg); }
.main .block-container { padding: 2rem 2.5rem 4rem; }

/* ── hide default streamlit chrome ── */
#MainMenu, footer, header { visibility: hidden; }

/* ── sidebar ── */
section[data-testid="stSidebar"] {
    background: var(--surface);
    border-right: 1px solid var(--border);
}
section[data-testid="stSidebar"] .stRadio label {
    font-family: 'DM Sans', sans-serif;
    font-size: 0.88rem;
    font-weight: 500;
    letter-spacing: .03em;
    padding: 8px 12px;
    border-radius: 8px;
    transition: background .15s;
}
section[data-testid="stSidebar"] .stRadio label:hover {
    background: rgba(245,158,11,.1);
    color: var(--amber);
}

/* ── page title ── */
.page-title {
    font-family: 'Syne', sans-serif;
    font-size: 2.2rem;
    font-weight: 800;
    letter-spacing: -.02em;
    background: linear-gradient(90deg, var(--amber) 0%, var(--amber2) 60%, #fff8e1 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: .2rem;
}
.page-sub {
    font-size: .85rem;
    color: var(--muted);
    margin-bottom: 2rem;
    font-weight: 300;
}

/* ── metric cards ── */
.metric-row { display: flex; gap: 16px; flex-wrap: wrap; margin-bottom: 2rem; }
.metric-card {
    flex: 1; min-width: 160px;
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 20px 24px;
    position: relative;
    overflow: hidden;
}
.metric-card::before {
    content: '';
    position: absolute; top:0; left:0; right:0; height:3px;
    background: linear-gradient(90deg, var(--amber), var(--teal));
}
.metric-card .label {
    font-size:.72rem; letter-spacing:.1em; text-transform:uppercase;
    color: var(--muted); margin-bottom: 6px;
}
.metric-card .value {
    font-family:'Syne',sans-serif; font-size:2rem; font-weight:700;
    color: var(--amber);
}
.metric-card .delta {
    font-size:.75rem; color:var(--teal); margin-top:2px;
}

/* ── glass card ── */
.glass {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 24px;
    margin-bottom: 1.5rem;
}
.glass h4 {
    font-family:'Syne',sans-serif;
    font-size:1rem; font-weight:700;
    color: var(--amber2);
    margin-bottom: 12px;
    letter-spacing:.02em;
}

/* ── section header ── */
.sec-head {
    font-family:'Syne',sans-serif;
    font-size:1.15rem; font-weight:700;
    color:var(--text);
    margin: 1.8rem 0 .8rem;
    padding-bottom: 6px;
    border-bottom: 1px solid var(--border);
}

/* ── tag badges ── */
.badge {
    display:inline-block;
    padding:2px 10px;
    border-radius:99px;
    font-size:.7rem;
    font-weight:600;
    letter-spacing:.04em;
}
.badge-amber  { background:rgba(245,158,11,.15);  color:var(--amber);  border:1px solid rgba(245,158,11,.3);  }
.badge-teal   { background:rgba(20,184,166,.15);  color:var(--teal);   border:1px solid rgba(20,184,166,.3);  }
.badge-rose   { background:rgba(244,63,94,.15);   color:var(--rose);   border:1px solid rgba(244,63,94,.3);   }
.badge-blue   { background:rgba(59,130,246,.15);  color:var(--blue);   border:1px solid rgba(59,130,246,.3);  }

/* ── parking grid ── */
.park-grid { display:flex; flex-wrap:wrap; gap:10px; padding: 8px 0; }
.park-slot {
    width:60px; height:60px;
    border-radius:10px;
    display:flex; flex-direction:column; align-items:center; justify-content:center;
    font-size:.62rem; font-weight:600; letter-spacing:.04em;
    transition: all .25s ease;
    cursor:default;
    position:relative;
}
.park-free {
    background:rgba(20,184,166,.12);
    border:1.5px solid var(--teal);
    color:var(--teal);
}
.park-free::after {
    content:'FREE';
    font-size:.5rem;
    display:block;
    opacity:.7;
}
.park-occupied {
    background:rgba(245,158,11,.15);
    border:1.5px solid var(--amber);
    color:var(--amber);
}
.park-occupied::after {
    content:'BUS';
    font-size:.5rem;
    display:block;
    opacity:.7;
}

/* ── buttons ── */
.stButton > button {
    background: linear-gradient(135deg, var(--amber), #d97706) !important;
    color: #0a0e1a !important;
    font-family: 'Syne', sans-serif !important;
    font-weight: 700 !important;
    border: none !important;
    border-radius: 10px !important;
    padding: 10px 24px !important;
    letter-spacing: .04em !important;
    transition: opacity .15s !important;
}
.stButton > button:hover { opacity: .88 !important; }

/* ── slider ── */
.stSlider [data-testid="stSlider"] > div > div { background: var(--amber) !important; }

/* ── dataframe ── */
.stDataFrame { border-radius: 12px; overflow: hidden; }

/* ── simulation dot ── */
@keyframes pulse { 0%,100%{transform:scale(1);opacity:1} 50%{transform:scale(1.35);opacity:.7} }
.sim-active { animation: pulse 1s infinite; }

/* ── scrollbar ── */
::-webkit-scrollbar { width:6px; height:6px; }
::-webkit-scrollbar-track { background: var(--bg); }
::-webkit-scrollbar-thumb { background: var(--border); border-radius:4px; }

</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# SESSION STATE / INIT
# ─────────────────────────────────────────────────────────────────────────────

if "conn" not in st.session_state:
    st.session_state.conn = get_connection()

if "db_ready" not in st.session_state:
    initialize_database(st.session_state.conn)
    generate_students(st.session_state.conn, 80)
    st.session_state.db_ready = True

conn = st.session_state.conn


# ─────────────────────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────────────────────

PLOTLY_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font_color="#e2e8f0",
    font_family="DM Sans",
    margin=dict(l=20, r=20, t=40, b=20),
    colorway=["#f59e0b","#14b8a6","#3b82f6","#f43f5e","#8b5cf6","#ec4899"],
)

def apply_layout(fig, title="", height=400):
    fig.update_layout(
        **PLOTLY_LAYOUT,
        title=dict(text=title, font=dict(family="Syne", size=14, color="#f59e0b")),
        height=height,
        xaxis=dict(gridcolor="#1e2d45", linecolor="#1e2d45", zerolinecolor="#1e2d45"),
        yaxis=dict(gridcolor="#1e2d45", linecolor="#1e2d45", zerolinecolor="#1e2d45"),
    )
    return fig


def metric_html(label, value, delta=""):
    delta_html = f'<div class="delta">↑ {delta}</div>' if delta else ""
    return f"""
    <div class="metric-card">
        <div class="label">{label}</div>
        <div class="value">{value}</div>
        {delta_html}
    </div>"""


# ─────────────────────────────────────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("""
    <div style="padding:20px 0 24px;">
        <div style="font-family:'Syne',sans-serif;font-size:1.35rem;font-weight:800;
                    color:#f59e0b;letter-spacing:-.01em;">🚌 UniRoute</div>
        <div style="font-size:.72rem;color:#64748b;margin-top:2px;">Dehradun · Campus Transit</div>
    </div>
    """, unsafe_allow_html=True)

    page = st.radio("", [
        "🏠  Dashboard",
        "👥  Students",
        "📊  Demand Analysis",
        "🗺️  Travel Routes",
        "🚌  Bus Simulation",
        "🅿️  Parking",
        "⚡  Performance",
    ], label_visibility="collapsed")

    st.markdown("---")
    st.markdown("""
    <div style="font-size:.68rem;color:#64748b;line-height:1.7;">
        <b style='color:#94a3b8;'>Algorithms</b><br>
        Dijkstra · Greedy · FCFS<br>
        SQL GROUP BY · Min-Heap<br><br>
        <b style='color:#94a3b8;'>Data</b><br>
        SQLite · Pandas · Plotly
    </div>
    """, unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# PAGE: DASHBOARD
# ─────────────────────────────────────────────────────────────────────────────

if "Dashboard" in page:
    st.markdown('<div class="page-title">Dashboard</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">University Bus Route Management · Dehradun Campus</div>',
                unsafe_allow_html=True)

    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM students")
    total_students = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM buses")
    total_buses = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM stops")
    total_stops = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM parking_slots WHERE is_occupied=0")
    free_slots = cur.fetchone()[0]

    # Metric row
    st.markdown(
        '<div class="metric-row">'
        + metric_html("Total Students",   total_students,   "registered")
        + metric_html("Active Buses",     total_buses,      "fleet")
        + metric_html("Route Stops",      total_stops,      "Dehradun")
        + metric_html("Free Parking",     free_slots,       "slots")
        + '</div>', unsafe_allow_html=True
    )

    col1, col2 = st.columns([3, 2])

    with col1:
        st.markdown('<div class="glass"><h4>📍 Student Distribution by Stop</h4>', unsafe_allow_html=True)
        demand_df = analyze_demand(conn)
        fig = go.Figure(go.Bar(
            x=demand_df["stop_name"],
            y=demand_df["count"],
            marker=dict(
                color=demand_df["count"],
                colorscale=[[0,"#1e3a5f"],[0.5,"#f59e0b"],[1,"#fde68a"]],
                showscale=False,
                line=dict(width=0)
            ),
            text=demand_df["count"],
            textposition="outside",
            textfont=dict(size=11, color="#e2e8f0")
        ))
        apply_layout(fig, "Passengers per Stop", 340)
        fig.update_xaxes(tickangle=-30, tickfont=dict(size=10))
        st.plotly_chart(fig, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with col2:
        st.markdown('<div class="glass"><h4>🥧 Route Coverage</h4>', unsafe_allow_html=True)
        fig2 = go.Figure(go.Pie(
            labels=demand_df["stop_name"],
            values=demand_df["count"],
            hole=.55,
            marker=dict(
                colors=["#f59e0b","#14b8a6","#3b82f6","#f43f5e","#8b5cf6",
                        "#ec4899","#06b6d4","#10b981","#a78bfa","#fb923c","#84cc16"],
                line=dict(color="#0a0e1a", width=2)
            ),
            textinfo="none"
        ))
        apply_layout(fig2, "Distribution", 340)
        fig2.update_layout(showlegend=True,
            legend=dict(font=dict(size=9), bgcolor="rgba(0,0,0,0)"))
        st.plotly_chart(fig2, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # Quick stats
    st.markdown('<div class="glass">', unsafe_allow_html=True)
    st.markdown('<h4>⚡ System Snapshot</h4>', unsafe_allow_html=True)
    graph = build_graph(conn)
    dist = dijkstra(graph, "Graphic Era University")
    valid = {k: v for k, v in dist.items() if v < float("inf") and v > 0}
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Max Distance",   f'{max(valid.values()):.1f} km')
    c2.metric("Min Distance",   f'{min(valid.values()):.1f} km')
    c3.metric("Avg Distance",   f'{np.mean(list(valid.values())):.1f} km')
    c4.metric("Graph Nodes",    len(dist))
    st.markdown('</div>', unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# PAGE: STUDENTS
# ─────────────────────────────────────────────────────────────────────────────

elif "Students" in page:
    st.markdown('<div class="page-title">Student Registry</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">Generate & manage student boarding data</div>',
                unsafe_allow_html=True)

    st.markdown('<div class="glass">', unsafe_allow_html=True)
    st.markdown('<h4>Generate Student Dataset</h4>', unsafe_allow_html=True)
    n = st.slider("Number of Students", 20, 500, 100, 10)
    if st.button("🎲 Generate Students"):
        with st.spinner("Generating..."):
            generate_students(conn, n)
        st.success(f"✅ {n} students generated and stored in database.")
        st.balloons()
    st.markdown('</div>', unsafe_allow_html=True)

    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM students")
    total = cur.fetchone()[0]
    if total > 0:
        st.markdown('<div class="glass">', unsafe_allow_html=True)
        st.markdown(f'<h4>Student Records <span class="badge badge-amber">{total} total</span></h4>',
                    unsafe_allow_html=True)
        df = pd.read_sql_query(
            "SELECT student_id AS ID, name AS Name, stop_name AS [Boarding Stop] FROM students LIMIT 200",
            conn
        )
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.markdown('</div>', unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# PAGE: DEMAND ANALYSIS
# ─────────────────────────────────────────────────────────────────────────────

elif "Demand" in page:
    st.markdown('<div class="page-title">Demand Analysis</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">SQL GROUP BY — stops ranked by passenger demand</div>',
                unsafe_allow_html=True)

    demand_df = analyze_demand(conn)
    schedule  = greedy_bus_schedule(conn, demand_df)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown('<div class="glass"><h4>Demand by Stop</h4>', unsafe_allow_html=True)
        fig = px.bar(
            demand_df, x="count", y="stop_name", orientation="h",
            color="count",
            color_continuous_scale=["#1e3a5f","#f59e0b","#fde68a"],
            text="count"
        )
        apply_layout(fig, "", 380)
        fig.update_coloraxes(showscale=False)
        fig.update_traces(textposition="outside")
        st.plotly_chart(fig, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with col2:
        st.markdown('<div class="glass"><h4>Bus Schedule (Greedy)</h4>', unsafe_allow_html=True)
        sch_df = pd.DataFrame(schedule)
        st.dataframe(sch_df, use_container_width=True, hide_index=True)

        # Gauge: total buses deployed
        total_buses = sum(r["Buses Needed"] for r in schedule)
        fig_g = go.Figure(go.Indicator(
            mode="gauge+number",
            value=total_buses,
            title={"text": "Total Buses Deployed", "font": {"color": "#e2e8f0", "family": "Syne"}},
            gauge=dict(
                axis=dict(range=[0, 20], tickcolor="#e2e8f0"),
                bar=dict(color="#f59e0b"),
                bgcolor="#161f30",
                bordercolor="#1e2d45",
                steps=[
                    dict(range=[0, 7], color="#1e2d45"),
                    dict(range=[7, 14], color="#1e3a5f"),
                    dict(range=[14, 20], color="#1f2d40"),
                ],
                threshold=dict(line=dict(color="#f43f5e", width=3), thickness=.75, value=16)
            ),
            number=dict(font=dict(color="#f59e0b", family="Syne"))
        ))
        apply_layout(fig_g, "", 280)
        st.plotly_chart(fig_g, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# PAGE: TRAVEL ROUTES
# ─────────────────────────────────────────────────────────────────────────────

elif "Travel" in page:
    st.markdown('<div class="page-title">Travel Routes</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">Dijkstra shortest paths from Graphic Era University</div>',
                unsafe_allow_html=True)

    graph  = build_graph(conn)
    coords = get_stop_coords(conn)
    dist   = dijkstra(graph, "Graphic Era University")

    # ── Route map ────────────────────────────────────────────────────────
    st.markdown('<div class="glass"><h4>🗺️ Dehradun Route Network</h4>', unsafe_allow_html=True)
    fig_map = go.Figure()

    # Draw route edges
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT source, destination FROM routes")
    seen = set()
    for src, dst in cur.fetchall():
        key = tuple(sorted([src, dst]))
        if key in seen or src not in coords or dst not in coords:
            continue
        seen.add(key)
        s_lat, s_lon = coords[src]
        d_lat, d_lon = coords[dst]
        fig_map.add_trace(go.Scattermapbox(
            lat=[s_lat, d_lat], lon=[s_lon, d_lon],
            mode="lines",
            line=dict(color="#1e3a5f", width=2),
            hoverinfo="none",
            showlegend=False
        ))

    # Draw stops
    stop_names = list(coords.keys())
    lats  = [coords[s][0] for s in stop_names]
    lons  = [coords[s][1] for s in stop_names]
    dists = [round(dist.get(s, 0), 2) for s in stop_names]
    colors = ["#f59e0b" if s == "Graphic Era University" else "#14b8a6" for s in stop_names]
    sizes  = [20 if s == "Graphic Era University" else 14 for s in stop_names]

    fig_map.add_trace(go.Scattermapbox(
        lat=lats, lon=lons,
        mode="markers+text",
        marker=dict(size=sizes, color=colors, opacity=0.95),
        text=[s.split()[0] for s in stop_names],
        textposition="top right",
        textfont=dict(size=10, color="#e2e8f0"),
        customdata=dists,
        hovertemplate="<b>%{text}</b><br>Distance: %{customdata} km<extra></extra>",
        showlegend=False
    ))

    fig_map.update_layout(
        mapbox=dict(
            style="carto-darkmatter",
            center=dict(lat=30.305, lon=78.035),
            zoom=11.5,
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=0, r=0, t=0, b=0),
        height=450,
    )
    st.plotly_chart(fig_map, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

    # ── Shortest distances table ──────────────────────────────────────────
    col1, col2 = st.columns(2)
    with col1:
        st.markdown('<div class="glass"><h4>Shortest Distances (km)</h4>', unsafe_allow_html=True)
        dist_rows = [(k, round(v, 2), round(v / 25 * 60, 1))
                     for k, v in dist.items() if v < float("inf") and v > 0]
        dist_df = pd.DataFrame(dist_rows, columns=["Stop","Distance (km)","Est. Time (min)"])
        st.dataframe(dist_df.sort_values("Distance (km)"), use_container_width=True, hide_index=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with col2:
        st.markdown('<div class="glass"><h4>Travel Time Distribution</h4>', unsafe_allow_html=True)
        graph2 = build_graph(conn)
        travel_df = student_travel_analysis(conn, graph2)
        fig_hist = px.histogram(
            travel_df, x="Est. Time (min)", nbins=20,
            color_discrete_sequence=["#f59e0b"]
        )
        apply_layout(fig_hist, "Students by Travel Time", 300)
        fig_hist.update_traces(marker_line_width=0)
        st.plotly_chart(fig_hist, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# PAGE: BUS SIMULATION (DEHRADUN MAP)
# ─────────────────────────────────────────────────────────────────────────────

elif "Simulation" in page:
    st.markdown('<div class="page-title">Bus Simulation</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">Animated FCFS boarding — buses depart from Graphic Era University</div>',
                unsafe_allow_html=True)

    coords = get_stop_coords(conn)
    demand_df = analyze_demand(conn)
    schedule  = greedy_bus_schedule(conn, demand_df)
    boarding  = fcfs_boarding_simulation(conn, build_graph(conn))

    # Controls
    col_ctrl1, col_ctrl2, col_ctrl3 = st.columns([2, 2, 1])
    with col_ctrl1:
        speed = st.select_slider("Animation Speed", ["Slow","Normal","Fast"], value="Normal")
    with col_ctrl2:
        selected_stop = st.selectbox(
            "Highlight route to stop",
            ["All"] + [s["Stop"] for s in schedule]
        )
    with col_ctrl3:
        run = st.button("▶ Run Simulation")

    SPEED_MAP = {"Slow": 0.8, "Normal": 0.4, "Fast": 0.1}
    delay = SPEED_MAP[speed]

    hub = "Graphic Era University"
    hub_lat, hub_lon = coords[hub]

    # ── Static route map ──────────────────────────────────────────────────
    st.markdown('<div class="glass"><h4>🗺️ Live Bus Route Map — Dehradun</h4>', unsafe_allow_html=True)
    map_placeholder = st.empty()

    def draw_map(active_stop=None, bus_lat=None, bus_lon=None, progress=0.0):
        fig = go.Figure()

        # Route lines
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT source, destination FROM routes")
        seen = set()
        for src, dst in cur.fetchall():
            key = tuple(sorted([src, dst]))
            if key in seen or src not in coords or dst not in coords:
                continue
            seen.add(key)
            s_lat, s_lon = coords[src]
            d_lat, d_lon = coords[dst]
            is_active = (active_stop in [src, dst]) and active_stop is not None
            fig.add_trace(go.Scattermapbox(
                lat=[s_lat, d_lat], lon=[s_lon, d_lon],
                mode="lines",
                line=dict(color="#f59e0b" if is_active else "#1e3a5f",
                          width=4 if is_active else 1.5),
                hoverinfo="none", showlegend=False
            ))

        # All stops
        for s_name, (s_lat, s_lon) in coords.items():
            is_hub     = s_name == hub
            is_active  = s_name == active_stop
            color = "#f59e0b" if is_hub else ("#f43f5e" if is_active else "#14b8a6")
            size  = 22 if is_hub else (18 if is_active else 12)
            fig.add_trace(go.Scattermapbox(
                lat=[s_lat], lon=[s_lon],
                mode="markers+text",
                marker=dict(size=size, color=color, opacity=0.95),
                text=[s_name.split()[0]],
                textposition="top right",
                textfont=dict(size=10, color="#e2e8f0"),
                hovertemplate=f"<b>{s_name}</b><extra></extra>",
                showlegend=False
            ))

        # Animated bus marker
        if bus_lat is not None:
            fig.add_trace(go.Scattermapbox(
                lat=[bus_lat], lon=[bus_lon],
                mode="markers+text",
                marker=dict(size=20, color="#fbbf24", symbol="bus"),
                text=["🚌"],
                textposition="top center",
                hovertemplate="<b>Bus in Transit</b><extra></extra>",
                showlegend=False
            ))

        fig.update_layout(
            mapbox=dict(
                style="carto-darkmatter",
                center=dict(lat=30.305, lon=78.035),
                zoom=11.5,
            ),
            paper_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=0, r=0, t=0, b=0),
            height=480,
        )
        return fig

    # ── Filter for selected stop ──────────────────────────────────────────
    if selected_stop == "All":
        active_init = None
    else:
        active_init = selected_stop

    map_placeholder.plotly_chart(draw_map(active_stop=active_init),
                                  use_container_width=True)

    # ── Simulation run ────────────────────────────────────────────────────
    if run:
        stops_to_visit = (
            [s["Stop"] for s in schedule]
            if selected_stop == "All"
            else [selected_stop]
        )

        status_placeholder = st.empty()
        log_placeholder    = st.empty()
        log_rows = []

        for stop_name in stops_to_visit:
            if stop_name not in coords:
                continue

            s_lat, s_lon = coords[stop_name]
            n_steps = 30

            # Animate bus along route
            for step in range(n_steps + 1):
                t  = step / n_steps
                b_lat = hub_lat + (s_lat - hub_lat) * t
                b_lon = hub_lon + (s_lon - hub_lon) * t
                map_placeholder.plotly_chart(
                    draw_map(active_stop=stop_name, bus_lat=b_lat, bus_lon=b_lon),
                    use_container_width=True
                )
                time.sleep(delay / n_steps)

            # Boarding
            boarded_info = next((b for b in boarding if b["Stop"] == stop_name), None)
            boarded  = boarded_info["Boarded"]   if boarded_info else 0
            leftover = boarded_info["Leftover"]  if boarded_info else 0

            log_rows.append({
                "🚌 Stop": stop_name,
                "Boarded": boarded,
                "Leftover": leftover,
                "Status": "✅ Full" if leftover == 0 else "⚠️ Overflow"
            })
            log_placeholder.dataframe(
                pd.DataFrame(log_rows), use_container_width=True, hide_index=True
            )

            status_placeholder.markdown(
                f'<div class="glass"><h4>🚌 Departing → {stop_name}</h4>'
                f'Boarded: <span class="badge badge-teal">{boarded}</span>&nbsp;'
                f'Leftover: <span class="badge badge-rose">{leftover}</span></div>',
                unsafe_allow_html=True
            )
            time.sleep(delay * 3)

            # Return bus to hub
            for step in range(n_steps + 1):
                t = step / n_steps
                b_lat = s_lat + (hub_lat - s_lat) * t
                b_lon = s_lon + (hub_lon - s_lon) * t
                map_placeholder.plotly_chart(
                    draw_map(active_stop=stop_name, bus_lat=b_lat, bus_lon=b_lon),
                    use_container_width=True
                )
                time.sleep(delay / n_steps)

        map_placeholder.plotly_chart(draw_map(), use_container_width=True)
        status_placeholder.markdown(
            '<div class="glass"><h4>✅ Simulation Complete</h4>All buses have returned to Graphic Era University.</div>',
            unsafe_allow_html=True
        )
        st.balloons()

    st.markdown('</div>', unsafe_allow_html=True)

    # FCFS boarding table
    st.markdown('<div class="glass"><h4>FCFS Boarding Log</h4>', unsafe_allow_html=True)
    b_df = pd.DataFrame(boarding)
    if not b_df.empty:
        st.dataframe(b_df, use_container_width=True, hide_index=True)
    st.markdown('</div>', unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# PAGE: PARKING
# ─────────────────────────────────────────────────────────────────────────────

elif "Parking" in page:
    st.markdown('<div class="page-title">Parking Management</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">Nearest-slot FCFS allocation — buses park in closest available slot</div>',
                unsafe_allow_html=True)

    parking_df = get_parking_status(conn)
    free_count  = (parking_df["is_occupied"] == 0).sum()
    occ_count   = (parking_df["is_occupied"] == 1).sum()
    total_slots = len(parking_df)

    # Metrics
    st.markdown(
        '<div class="metric-row">'
        + metric_html("Total Slots",     total_slots)
        + metric_html("Free Slots",      free_count,  "available")
        + metric_html("Occupied Slots",  occ_count,   "buses parked")
        + metric_html("Occupancy",       f"{int(occ_count/total_slots*100)}%")
        + '</div>', unsafe_allow_html=True
    )

    # Controls
    col1, col2, col3 = st.columns([2, 2, 1])
    with col1:
        bus_id_input = st.number_input("Bus ID to Park", min_value=1, max_value=8, value=1, step=1)
    with col2:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("🅿️ Allocate Nearest Slot"):
            result = allocate_nearest_parking(conn, int(bus_id_input))
            if result:
                st.success(
                    f"✅ Bus {result['bus_id']} → Slot **{result['label']}** "
                    f"({result['distance_m']} m from entry) at {result['time']}"
                )
            else:
                st.error("❌ No free parking slots available.")
            st.rerun()
    with col3:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("🔄 Reset All"):
            reset_parking(conn)
            st.success("All slots freed.")
            st.rerun()

    # Visual grid
    parking_df = get_parking_status(conn)
    st.markdown('<div class="glass"><h4>🅿️ Parking Grid — Sorted by Distance from Entry</h4>',
                unsafe_allow_html=True)

    slots_html = '<div class="park-grid">'
    for _, row in parking_df.iterrows():
        label  = row["slot_label"]
        dist_m = row["distance_from_entry"]
        occ    = row["is_occupied"]
        bus    = row["occupied_by_bus"]
        tip    = f"Bus {bus}" if occ else f"{dist_m}m"
        cls    = "park-occupied" if occ else "park-free"
        slots_html += (
            f'<div class="park-slot {cls}" title="{tip}">'
            f'<span>{label}</span>'
            f'<span style="font-size:.55rem;opacity:.6;">{dist_m}m</span>'
            f'</div>'
        )
    slots_html += '</div>'
    st.markdown(slots_html, unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    # Bar chart of distances
    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown('<div class="glass"><h4>Slot Distances from Entry</h4>', unsafe_allow_html=True)
        fig_bar = go.Figure(go.Bar(
            x=parking_df["slot_label"],
            y=parking_df["distance_from_entry"],
            marker=dict(
                color=["#f59e0b" if o else "#14b8a6" for o in parking_df["is_occupied"]],
                line=dict(width=0)
            ),
            text=parking_df["distance_from_entry"],
            textposition="outside",
            textfont=dict(size=9)
        ))
        apply_layout(fig_bar, "Distance (m) — 🟡 Occupied  🟢 Free", 300)
        st.plotly_chart(fig_bar, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with col_b:
        st.markdown('<div class="glass"><h4>Current Allocation Table</h4>', unsafe_allow_html=True)
        display_df = parking_df[["slot_label","distance_from_entry","is_occupied","occupied_by_bus","allocated_at"]].copy()
        display_df.columns = ["Slot","Distance (m)","Occupied","Bus ID","Time"]
        display_df["Occupied"] = display_df["Occupied"].map({0: "🟢 Free", 1: "🟡 Occupied"})
        display_df["Bus ID"]   = display_df["Bus ID"].fillna("—")
        display_df["Time"]     = display_df["Time"].fillna("—")
        st.dataframe(display_df, use_container_width=True, hide_index=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # Individual release
    st.markdown('<div class="glass"><h4>Release a Slot</h4>', unsafe_allow_html=True)
    occ_slots = parking_df[parking_df["is_occupied"] == 1]
    if not occ_slots.empty:
        opts = {f"Slot {r['slot_label']} (Bus {r['occupied_by_bus']})": r["slot_id"]
                for _, r in occ_slots.iterrows()}
        chosen = st.selectbox("Select occupied slot to release", list(opts.keys()))
        if st.button("🔓 Release Selected Slot"):
            release_parking(conn, opts[chosen])
            st.success(f"✅ {chosen} released.")
            st.rerun()
    else:
        st.info("No occupied slots to release.")
    st.markdown('</div>', unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# PAGE: PERFORMANCE
# ─────────────────────────────────────────────────────────────────────────────

elif "Performance" in page:
    st.markdown('<div class="page-title">Performance Benchmark</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">Wall-clock runtime vs dataset size — algorithm complexity analysis</div>',
                unsafe_allow_html=True)

    if st.button("⚡ Run Benchmark"):
        with st.spinner("Benchmarking algorithms across dataset sizes…"):
            bench_df = benchmark(conn)

        st.markdown('<div class="glass"><h4>Benchmark Results</h4>', unsafe_allow_html=True)
        st.dataframe(bench_df, use_container_width=True, hide_index=True)
        st.markdown('</div>', unsafe_allow_html=True)

        col1, col2 = st.columns(2)
        with col1:
            st.markdown('<div class="glass"><h4>Dijkstra + Travel Analysis</h4>', unsafe_allow_html=True)
            fig1 = go.Figure()
            fig1.add_trace(go.Scatter(
                x=bench_df["Students"], y=bench_df["Dijkstra+Travel (ms)"],
                mode="lines+markers",
                line=dict(color="#f59e0b", width=2.5),
                marker=dict(size=9, color="#f59e0b"),
                name="Dijkstra + Travel"
            ))
            apply_layout(fig1, "Time (ms) vs Students", 320)
            fig1.update_yaxes(title_text="ms")
            fig1.update_xaxes(title_text="# Students")
            st.plotly_chart(fig1, use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)

        with col2:
            st.markdown('<div class="glass"><h4>Demand SQL Query</h4>', unsafe_allow_html=True)
            fig2 = go.Figure()
            fig2.add_trace(go.Scatter(
                x=bench_df["Students"], y=bench_df["Demand SQL (ms)"],
                mode="lines+markers",
                line=dict(color="#14b8a6", width=2.5),
                marker=dict(size=9, color="#14b8a6"),
                name="SQL GROUP BY",
                fill="tozeroy",
                fillcolor="rgba(20,184,166,.08)"
            ))
            apply_layout(fig2, "Time (ms) vs Students", 320)
            fig2.update_yaxes(title_text="ms")
            fig2.update_xaxes(title_text="# Students")
            st.plotly_chart(fig2, use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)

        # Complexity notes
        st.markdown("""
        <div class="glass">
        <h4>📐 Algorithm Complexity Reference</h4>
        <table style="width:100%;font-size:.82rem;border-collapse:collapse;">
          <tr style="color:#64748b;border-bottom:1px solid #1e2d45;">
            <th style="text-align:left;padding:8px;">Algorithm</th>
            <th style="text-align:left;padding:8px;">Time</th>
            <th style="text-align:left;padding:8px;">Space</th>
            <th style="text-align:left;padding:8px;">Used For</th>
          </tr>
          <tr><td style="padding:8px;">Dijkstra (min-heap)</td><td><span class="badge badge-amber">O((V+E) log V)</span></td><td>O(V)</td><td>Shortest bus routes</td></tr>
          <tr style="background:rgba(255,255,255,.02);"><td style="padding:8px;">Greedy Scheduling</td><td><span class="badge badge-teal">O(n)</span></td><td>O(n)</td><td>Bus assignment per stop</td></tr>
          <tr><td style="padding:8px;">FCFS Boarding</td><td><span class="badge badge-teal">O(n)</span></td><td>O(n)</td><td>Student boarding order</td></tr>
          <tr style="background:rgba(255,255,255,.02);"><td style="padding:8px;">Nearest Parking</td><td><span class="badge badge-teal">O(n)</span></td><td>O(1)</td><td>Slot allocation by distance</td></tr>
          <tr><td style="padding:8px;">SQL GROUP BY</td><td><span class="badge badge-blue">O(n log n)</span></td><td>O(S)</td><td>Demand aggregation</td></tr>
        </table>
        </div>
        """, unsafe_allow_html=True)

    else:
        st.markdown("""
        <div class="glass" style="text-align:center;padding:60px 20px;">
            <div style="font-size:3rem;margin-bottom:16px;">⚡</div>
            <div style="font-family:'Syne',sans-serif;font-size:1.2rem;color:#f59e0b;font-weight:700;">
                Click "Run Benchmark" to start
            </div>
            <div style="color:#64748b;margin-top:8px;font-size:.85rem;">
                Tests Dijkstra + Travel Analysis and SQL GROUP BY across 5 dataset sizes (50 → 1000 students)
            </div>
        </div>
        """, unsafe_allow_html=True)
