"""
University Bus Route Management System - Backend
================================================
Algorithms used:
  - Dijkstra's (min-heap)           : O((V + E) log V)
  - Greedy Bus Scheduling           : O(n)
  - FCFS Boarding Simulation        : O(n)
  - Linear-search Nearest Parking   : O(n)  -- FCFS nearest slot
  - SQL GROUP BY demand analysis    : O(n log n)
"""

import sqlite3
import random
import heapq
import time
import pandas as pd

DB_PATH = "university_bus_advanced.db"


# ─────────────────────────────────────────────
# DATABASE
# ─────────────────────────────────────────────

def get_connection():
    """Return a persistent SQLite connection."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def initialize_database(conn):
    """
    Drop & recreate all tables, then seed with Dehradun-realistic data.
    Time Complexity  : O(S + R + B + P)  where S=stops, R=routes, B=buses, P=parking
    Space Complexity : O(S + R + B + P)
    """
    cur = conn.cursor()
    cur.executescript("""
        DROP TABLE IF EXISTS students;
        DROP TABLE IF EXISTS stops;
        DROP TABLE IF EXISTS routes;
        DROP TABLE IF EXISTS buses;
        DROP TABLE IF EXISTS parking_slots;
        DROP TABLE IF EXISTS boarding_log;

        CREATE TABLE students (
            student_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT    NOT NULL,
            stop_name   TEXT    NOT NULL
        );

        CREATE TABLE stops (
            stop_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            stop_name TEXT    NOT NULL UNIQUE,
            latitude  REAL    NOT NULL,
            longitude REAL    NOT NULL
        );

        CREATE TABLE routes (
            source      TEXT,
            destination TEXT,
            distance_km REAL
        );

        CREATE TABLE buses (
            bus_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            capacity INTEGER NOT NULL
        );

        CREATE TABLE parking_slots (
            slot_id           INTEGER PRIMARY KEY AUTOINCREMENT,
            slot_label        TEXT    NOT NULL,
            distance_from_entry INTEGER NOT NULL,
            is_occupied       INTEGER DEFAULT 0,
            occupied_by_bus   INTEGER DEFAULT NULL,
            allocated_at      TEXT    DEFAULT NULL
        );

        CREATE TABLE boarding_log (
            log_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            bus_id      INTEGER,
            stop_name   TEXT,
            boarded     INTEGER,
            leftover    INTEGER,
            timestamp   TEXT
        );
    """)

    # ── Real Dehradun landmark stops ──────────────────────────────────────
    # University = Graphic Era University (central hub)
    stops = [
        ("Graphic Era University",    30.2673, 78.0322),   # Hub
        ("ISBT Dehradun",             30.3165, 78.0322),
        ("Clock Tower",               30.3245, 78.0425),
        ("Rajpur Road",               30.3400, 78.0600),
        ("Prem Nagar",                30.2800, 78.0100),
        ("Ballupur Chowk",            30.2900, 78.0500),
        ("Pacific Mall",              30.3100, 78.0450),
        ("IIT Roorkee Road",          30.2500, 77.9900),
        ("Saharanpur Chowk",          30.3050, 78.0150),
        ("Clement Town",              30.2450, 78.0200),
        ("Dalanwala",                 30.3280, 78.0400),
        ("Rispana Bridge",            30.3000, 78.0280),
    ]

    for name, lat, lon in stops:
        cur.execute("INSERT INTO stops (stop_name, latitude, longitude) VALUES (?,?,?)",
                    (name, lat, lon))

    # ── Routes (bidirectional, distances in km) ───────────────────────────
    hub = "Graphic Era University"
    raw_routes = [
        (hub, "ISBT Dehradun",       8.2),
        (hub, "Clock Tower",         9.0),
        (hub, "Rajpur Road",         11.5),
        (hub, "Prem Nagar",          5.5),
        (hub, "Ballupur Chowk",      4.8),
        (hub, "Pacific Mall",        7.3),
        (hub, "IIT Roorkee Road",    15.2),
        (hub, "Saharanpur Chowk",    6.9),
        (hub, "Clement Town",        6.1),
        (hub, "Dalanwala",           9.8),
        (hub, "Rispana Bridge",      5.3),
        # Inter-stop shortcuts
        ("ISBT Dehradun",    "Clock Tower",     2.1),
        ("Clock Tower",      "Rajpur Road",     3.2),
        ("Rajpur Road",      "Dalanwala",       3.5),
        ("Ballupur Chowk",   "Rispana Bridge",  2.4),
        ("Pacific Mall",     "Clock Tower",     2.8),
        ("Saharanpur Chowk", "Prem Nagar",      2.0),
        ("Clement Town",     "IIT Roorkee Road",5.0),
    ]

    for src, dst, dist in raw_routes:
        cur.execute("INSERT INTO routes VALUES (?,?,?)", (src, dst, dist))
        cur.execute("INSERT INTO routes VALUES (?,?,?)", (dst, src, dist))

    # ── Buses ─────────────────────────────────────────────────────────────
    for _ in range(8):
        cur.execute("INSERT INTO buses (capacity) VALUES (40)")

    # ── Parking slots (20 slots, distances 30-400 m from entry) ──────────
    # Closer slots have lower IDs — important for nearest-first FCFS logic
    distances = sorted([random.randint(30, 400) for _ in range(20)])
    for i, d in enumerate(distances, start=1):
        cur.execute(
            "INSERT INTO parking_slots (slot_label, distance_from_entry) VALUES (?,?)",
            (f"P{i:02d}", d)
        )

    conn.commit()


# ─────────────────────────────────────────────
# STUDENT GENERATION
# ─────────────────────────────────────────────

FIRST_NAMES = ["Aarav","Vivaan","Aditya","Rohan","Arjun","Priya","Ananya",
               "Ishaan","Shreya","Kabir","Diya","Riya","Karan","Sanya","Dev"]
LAST_NAMES  = ["Sharma","Gupta","Patel","Singh","Verma","Mehta","Joshi",
               "Agarwal","Chauhan","Rawat","Negi","Bisht","Thakur","Kumar"]

def generate_students(conn, n: int):
    """
    Insert n random students, each assigned to a random non-hub stop.
    Time  : O(n)
    Space : O(n)
    """
    cur = conn.cursor()
    cur.execute("SELECT stop_name FROM stops WHERE stop_name != 'Graphic Era University'")
    stops = [r[0] for r in cur.fetchall()]

    cur.execute("DELETE FROM students")
    rows = [
        (f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}",
         random.choice(stops))
        for _ in range(n)
    ]
    cur.executemany("INSERT INTO students (name, stop_name) VALUES (?,?)", rows)
    conn.commit()


# ─────────────────────────────────────────────
# GRAPH & DIJKSTRA
# ─────────────────────────────────────────────

def build_graph(conn) -> dict:
    """
    Build adjacency list from routes table.
    Time  : O(E)
    Space : O(V + E)
    """
    cur = conn.cursor()
    cur.execute("SELECT source, destination, distance_km FROM routes")
    graph = {}
    for src, dst, w in cur.fetchall():
        graph.setdefault(src, []).append((dst, w))
    return graph


def dijkstra(graph: dict, start: str) -> dict:
    """
    Single-source shortest paths via min-heap.
    Time  : O((V + E) log V)
    Space : O(V)
    """
    dist = {node: float("inf") for node in graph}
    dist[start] = 0
    heap = [(0.0, start)]

    while heap:
        d, node = heapq.heappop(heap)
        if d > dist[node]:          # stale entry
            continue
        for neighbour, weight in graph.get(node, []):
            nd = d + weight
            if nd < dist.get(neighbour, float("inf")):
                dist[neighbour] = nd
                heapq.heappush(heap, (nd, neighbour))
    return dist


# ─────────────────────────────────────────────
# DEMAND ANALYSIS
# ─────────────────────────────────────────────

def analyze_demand(conn) -> pd.DataFrame:
    """
    SQL GROUP BY demand count per stop.
    Time  : O(n log n)  (DB sort)
    Space : O(S)
    """
    return pd.read_sql_query(
        "SELECT stop_name, COUNT(*) AS count FROM students "
        "GROUP BY stop_name ORDER BY count DESC",
        conn
    )


# ─────────────────────────────────────────────
# STUDENT TRAVEL ANALYSIS
# ─────────────────────────────────────────────

def student_travel_analysis(conn, graph: dict) -> pd.DataFrame:
    """
    Compute shortest-path distance & estimated travel time for every student.
    Assumes average speed of 25 km/h in city traffic.
    Time  : O((V+E) log V + n)
    Space : O(V + n)
    """
    hub = "Graphic Era University"
    dist = dijkstra(graph, hub)

    cur = conn.cursor()
    cur.execute("SELECT student_id, name, stop_name FROM students")
    rows = cur.fetchall()

    AVG_SPEED_KMH = 25.0
    data = []
    for sid, name, stop in rows:
        d = dist.get(stop, 0)
        t = round((d / AVG_SPEED_KMH) * 60, 1)   # minutes
        data.append((sid, name, stop, hub, round(d, 2), t))

    return pd.DataFrame(data,
        columns=["StudentID","Name","Boarding Stop","Destination","Distance (km)","Est. Time (min)"])


# ─────────────────────────────────────────────
# GREEDY BUS SCHEDULING
# ─────────────────────────────────────────────

def greedy_bus_schedule(conn, demand_df: pd.DataFrame) -> list[dict]:
    """
    Greedy: assign buses stop-by-stop in demand order.
    Time  : O(n)
    Space : O(n)
    """
    cur = conn.cursor()
    cur.execute("SELECT capacity FROM buses LIMIT 1")
    cap = cur.fetchone()[0]

    schedule = []
    for _, row in demand_df.iterrows():
        buses_needed = int((row["count"] + cap - 1) // cap)
        schedule.append({
            "Stop":         row["stop_name"],
            "Students":     int(row["count"]),
            "Buses Needed": buses_needed,
            "Capacity Used (%)": round(row["count"] / (buses_needed * cap) * 100, 1)
        })
    return schedule


# ─────────────────────────────────────────────
# FCFS BOARDING SIMULATION
# ─────────────────────────────────────────────

def fcfs_boarding_simulation(conn, graph: dict) -> list[dict]:
    """
    First-Come-First-Served boarding: students at each stop board buses
    in arrival order until capacity is filled.
    Time  : O(n)
    Space : O(n)
    """
    cur = conn.cursor()
    cur.execute("SELECT capacity FROM buses LIMIT 1")
    cap = cur.fetchone()[0]

    cur.execute("""
        SELECT stop_name, COUNT(*) AS cnt
        FROM students GROUP BY stop_name ORDER BY cnt DESC
    """)
    stops_data = cur.fetchall()

    cur.execute("SELECT bus_id FROM buses")
    bus_ids = [r[0] for r in cur.fetchall()]

    results, bus_idx = [], 0
    for stop, count in stops_data:
        waiting = count
        while waiting > 0 and bus_idx < len(bus_ids):
            boarded   = min(cap, waiting)
            leftover  = waiting - boarded
            results.append({
                "Bus ID":   bus_ids[bus_idx],
                "Stop":     stop,
                "Boarded":  boarded,
                "Leftover": leftover
            })
            waiting  = leftover
            bus_idx += 1

    return results


# ─────────────────────────────────────────────
# NEAREST PARKING (FCFS)
# ─────────────────────────────────────────────

def get_parking_status(conn) -> pd.DataFrame:
    """Return current snapshot of all parking slots."""
    return pd.read_sql_query(
        "SELECT slot_id, slot_label, distance_from_entry, is_occupied, "
        "       occupied_by_bus, allocated_at "
        "FROM parking_slots ORDER BY distance_from_entry",
        conn
    )


def allocate_nearest_parking(conn, bus_id: int) -> dict | None:
    """
    Allocate the nearest (smallest distance_from_entry) free slot to a bus.
    This is the FCFS nearest-slot policy.
    Time  : O(n)  -- linear scan ordered by distance
    Space : O(1)
    """
    cur = conn.cursor()
    cur.execute("""
        SELECT slot_id, slot_label, distance_from_entry
        FROM parking_slots
        WHERE is_occupied = 0
        ORDER BY distance_from_entry
        LIMIT 1
    """)
    slot = cur.fetchone()
    if not slot:
        return None

    slot_id, label, dist = slot
    ts = time.strftime("%H:%M:%S")
    cur.execute("""
        UPDATE parking_slots
        SET is_occupied=1, occupied_by_bus=?, allocated_at=?
        WHERE slot_id=?
    """, (bus_id, ts, slot_id))
    conn.commit()
    return {"slot_id": slot_id, "label": label, "distance_m": dist, "bus_id": bus_id, "time": ts}


def release_parking(conn, slot_id: int):
    """Free a parking slot."""
    conn.execute(
        "UPDATE parking_slots SET is_occupied=0, occupied_by_bus=NULL, allocated_at=NULL WHERE slot_id=?",
        (slot_id,)
    )
    conn.commit()


def reset_parking(conn):
    """Free all parking slots."""
    conn.execute("UPDATE parking_slots SET is_occupied=0, occupied_by_bus=NULL, allocated_at=NULL")
    conn.commit()


# ─────────────────────────────────────────────
# PERFORMANCE BENCHMARKING
# ─────────────────────────────────────────────

def benchmark(conn) -> pd.DataFrame:
    """
    Run Dijkstra + travel analysis at increasing student counts, record wall-clock time.
    Time  : O(k * ((V+E) log V + n_k))   k = number of sizes tested
    Space : O(max_n)
    """
    graph = build_graph(conn)
    sizes = [50, 100, 200, 500, 1000]
    records = []

    for n in sizes:
        generate_students(conn, n)
        t0 = time.perf_counter()
        student_travel_analysis(conn, graph)
        elapsed = (time.perf_counter() - t0) * 1000  # ms

        t1 = time.perf_counter()
        analyze_demand(conn)
        demand_ms = (time.perf_counter() - t1) * 1000

        records.append({
            "Students":          n,
            "Dijkstra+Travel (ms)": round(elapsed, 3),
            "Demand SQL (ms)":      round(demand_ms, 3)
        })

    return pd.DataFrame(records)


# ─────────────────────────────────────────────
# STOP COORDINATES HELPER
# ─────────────────────────────────────────────

def get_stop_coords(conn) -> dict:
    """Return {stop_name: (lat, lon)} dict."""
    cur = conn.cursor()
    cur.execute("SELECT stop_name, latitude, longitude FROM stops")
    return {r[0]: (r[1], r[2]) for r in cur.fetchall()}
