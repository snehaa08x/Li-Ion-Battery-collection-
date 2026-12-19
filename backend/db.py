import hashlib
import os
import secrets
import sqlite3
from datetime import datetime, timedelta

DB_PATH = os.path.join(os.path.dirname(__file__), "battery_tracking.db")

WORKFLOW_STAGES = [
    "COLLECTED",
    "RECORDED",
    "SORTED",
    "TRANSPORTED",
    "RECEIVED",
    "RECYCLED",
]


def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000)
    return f"{salt}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, expected = stored.split("$", 1)
        return hash_password(password, salt) == f"{salt}${expected}"
    except ValueError:
        return False


def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('citizen','staff','admin','recycler')),
            assigned_point_id INTEGER,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS collection_points (
            point_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            point_type TEXT NOT NULL CHECK(point_type IN ('collection_centre','authorized_recycler')),
            address TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            capacity_kg REAL NOT NULL DEFAULT 500,
            current_load_kg REAL NOT NULL DEFAULT 0,
            coverage_radius_km REAL NOT NULL DEFAULT 5.0,
            status TEXT NOT NULL CHECK(status IN ('active','full','maintenance')) DEFAULT 'active',
            contact_phone TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS collection_requests (
            request_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(user_id),
            point_id INTEGER NOT NULL REFERENCES collection_points(point_id),
            battery_type TEXT NOT NULL,
            source TEXT NOT NULL,
            condition TEXT NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            weight_kg REAL NOT NULL DEFAULT 0.5,
            status TEXT NOT NULL CHECK(status IN ('pending','approved','collected','rejected')) DEFAULT 'pending',
            notes TEXT DEFAULT '',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS batches (
            batch_id INTEGER PRIMARY KEY AUTOINCREMENT,
            batch_code TEXT NOT NULL UNIQUE,
            point_id INTEGER NOT NULL REFERENCES collection_points(point_id),
            recycler_id INTEGER REFERENCES collection_points(point_id),
            battery_type TEXT NOT NULL,
            total_quantity INTEGER NOT NULL,
            total_weight_kg REAL NOT NULL,
            condition_summary TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('COLLECTED','RECORDED','SORTED','TRANSPORTED','RECEIVED','RECYCLED')),
            created_by INTEGER NOT NULL REFERENCES users(user_id),
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS batteries (
            battery_id INTEGER PRIMARY KEY AUTOINCREMENT,
            batch_id INTEGER REFERENCES batches(batch_id) ON DELETE CASCADE,
            request_id INTEGER REFERENCES collection_requests(request_id),
            type TEXT NOT NULL,
            source TEXT NOT NULL,
            condition TEXT NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 1,
            weight_kg REAL NOT NULL DEFAULT 0.2,
            received_date TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS shipments (
            shipment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            batch_id INTEGER NOT NULL REFERENCES batches(batch_id) ON DELETE CASCADE,
            pickup_point_id INTEGER NOT NULL REFERENCES collection_points(point_id),
            destination_recycler_id INTEGER NOT NULL REFERENCES collection_points(point_id),
            vehicle_no TEXT NOT NULL,
            driver_name TEXT NOT NULL,
            dispatch_date TEXT NOT NULL,
            eta_date TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('scheduled','in_transit','delivered')) DEFAULT 'in_transit'
        );

        CREATE TABLE IF NOT EXISTS recycling_records (
            record_id INTEGER PRIMARY KEY AUTOINCREMENT,
            batch_id INTEGER NOT NULL UNIQUE REFERENCES batches(batch_id) ON DELETE CASCADE,
            recycler_id INTEGER NOT NULL REFERENCES collection_points(point_id),
            process_date TEXT NOT NULL,
            recovery_method TEXT NOT NULL,
            material_recovered_kg REAL NOT NULL,
            outcome TEXT NOT NULL,
            certificate_no TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS audit_logs (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            batch_id INTEGER NOT NULL REFERENCES batches(batch_id) ON DELETE CASCADE,
            status TEXT NOT NULL,
            changed_by INTEGER NOT NULL REFERENCES users(user_id),
            remarks TEXT DEFAULT '',
            timestamp TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS telemetry_readings (
            reading_id INTEGER PRIMARY KEY AUTOINCREMENT,
            point_id INTEGER NOT NULL REFERENCES collection_points(point_id) ON DELETE CASCADE,
            load_kg REAL NOT NULL,
            temperature_c REAL NOT NULL,
            humidity_pct REAL NOT NULL DEFAULT 45.0,
            gas_ppm INTEGER NOT NULL DEFAULT 120,
            safety_status TEXT NOT NULL CHECK(safety_status IN ('NORMAL','WARM','CRITICAL')) DEFAULT 'NORMAL',
            source_tag TEXT NOT NULL DEFAULT 'IoT-Bin-Sensor',
            recorded_at TEXT NOT NULL
        );
        """
    )
    conn.commit()
    seed_if_empty(conn)
    seed_telemetry_if_empty(conn)
    conn.close()


def seed_telemetry_if_empty(conn: sqlite3.Connection):
    if conn.execute("SELECT COUNT(*) FROM telemetry_readings").fetchone()[0] > 0:
        return
    now = datetime.now()
    ts = lambda mins_ago=0: (now - timedelta(minutes=mins_ago)).strftime("%Y-%m-%d %H:%M:%S")
    pts = conn.execute("SELECT point_id, current_load_kg, status FROM collection_points ORDER BY point_id").fetchall()
    rows = []
    sample_sensors = [
        (28.4, 42.0, 115, "NORMAL"),
        (37.2, 46.5, 295, "WARM"),
        (26.8, 40.0, 108, "NORMAL"),
        (41.5, 49.0, 330, "WARM"),
        (29.1, 44.0, 130, "NORMAL"),
        (31.0, 38.0, 145, "NORMAL"),
        (30.2, 39.5, 138, "NORMAL"),
    ]
    for idx, p in enumerate(pts):
        temp, hum, gas, sstat = sample_sensors[idx % len(sample_sensors)]
        rows.append((p["point_id"], p["current_load_kg"], temp, hum, gas, sstat, f"IoT-Node-{p['point_id']:02d}", ts(15 - idx * 2)))
    conn.executemany(
        """INSERT INTO telemetry_readings
           (point_id, load_kg, temperature_c, humidity_pct, gas_ppm, safety_status, source_tag, recorded_at)
           VALUES (?,?,?,?,?,?,?,?)""",
        rows,
    )
    conn.commit()


def seed_if_empty(conn: sqlite3.Connection):
    count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if count > 0:
        return

    now = datetime.now()
    ts = lambda days_ago=0, hrs=0: (now - timedelta(days=days_ago, hours=hrs)).strftime("%Y-%m-%d %H:%M:%S")
    pw = hash_password("demo123")

    # Collection Centres & Authorized Recyclers (Pune metro coordinates for realistic GIS demo)
    points = [
        ("Shivajinagar Eco Drop Hub", "collection_centre", "FC Road, Shivajinagar, Pune", 18.5308, 73.8475, 500, 185, 4.5, "active", "+91-98200-11001"),
        ("Kothrud Green Battery Point", "collection_centre", "Paud Road, Kothrud, Pune", 18.5074, 73.8077, 400, 360, 4.0, "active", "+91-98200-11002"),
        ("Viman Nagar Tech Waste Hub", "collection_centre", "Phoenix East Ave, Viman Nagar, Pune", 18.5679, 73.9143, 600, 140, 5.5, "active", "+91-98200-11003"),
        ("Hadapsar Industrial Drop Point", "collection_centre", "Magarpatta Rd, Hadapsar, Pune", 18.5089, 73.9259, 450, 450, 5.0, "full", "+91-98200-11004"),
        ("Pimpri-Chinchwad Civic Hub", "collection_centre", "PCMC Main Rd, Pimpri, Pune", 18.6298, 73.7997, 550, 210, 6.0, "active", "+91-98200-11005"),
        ("Ranjangaon Li-Ion Recovery Plant", "authorized_recycler", "MIDC Phase II, Ranjangaon, Pune", 18.7556, 74.2422, 5000, 1420, 25.0, "active", "+91-98200-22001"),
        ("Chakan Authorized E-Recycler", "authorized_recycler", "MIDC Chakan Sector 4, Pune", 18.7606, 73.8636, 4000, 980, 20.0, "active", "+91-98200-22002"),
    ]
    conn.executemany(
        """INSERT INTO collection_points
           (name, point_type, address, latitude, longitude, capacity_kg, current_load_kg, coverage_radius_km, status, contact_phone)
           VALUES (?,?,?,?,?,?,?,?,?,?)""",
        points,
    )

    users = [
        ("Anjali Bandare (Admin)", "admin@liiontrack.in", pw, "admin", None, ts(20)),
        ("Sneha Chakure (Staff)", "staff@liiontrack.in", pw, "staff", 1, ts(18)),
        ("Krishna Machundre (Citizen)", "citizen@liiontrack.in", pw, "citizen", None, ts(15)),
        ("Suyog Pawar (Recycler)", "recycler@liiontrack.in", pw, "recycler", 6, ts(15)),
        ("Aarav Deshmukh", "aarav@example.com", pw, "citizen", None, ts(10)),
    ]
    conn.executemany(
        "INSERT INTO users (name, email, password_hash, role, assigned_point_id, created_at) VALUES (?,?,?,?,?,?)",
        users,
    )

    requests = [
        (3, 1, "Laptop", "Personal Laptop", "Depleted", 3, 1.5, "collected", "Old Dell & HP batteries", ts(7)),
        (3, 2, "Phone", "Smartphone", "Swollen", 2, 0.25, "pending", "Handle with thermal pouch", ts(1)),
        (5, 3, "Power Bank", "Consumer Electronics", "Intact", 5, 2.0, "approved", "Office collection drive", ts(2)),
        (5, 1, "EV", "E-Scooter Pack", "Damaged", 1, 18.0, "pending", "Needs hazardous pickup", ts(0, 5)),
        (3, 5, "Laptop", "Workstation", "Depleted", 4, 2.2, "collected", "Batch verified", ts(5)),
    ]
    conn.executemany(
        """INSERT INTO collection_requests
           (user_id, point_id, battery_type, source, condition, quantity, weight_kg, status, notes, created_at)
           VALUES (?,?,?,?,?,?,?,?,?,?)""",
        requests,
    )

    batches = [
        ("BAT-2026-001", 1, 6, "Laptop & Phone", 42, 18.5, "Mostly Depleted", "RECYCLED", 2, ts(10), ts(3)),
        ("BAT-2026-002", 2, 7, "EV Module", 6, 94.0, "Damaged / End-of-Life", "TRANSPORTED", 2, ts(5), ts(1)),
        ("BAT-2026-003", 3, 6, "Power Bank", 28, 12.4, "Intact", "SORTED", 2, ts(3), ts(1)),
        ("BAT-2026-004", 5, None, "Phone & Tablet", 55, 8.2, "3 Swollen, 52 Depleted", "RECORDED", 2, ts(2), ts(2)),
        ("BAT-2026-005", 1, 6, "Laptop", 19, 9.5, "Depleted", "RECEIVED", 2, ts(6), ts(0, 6)),
    ]
    conn.executemany(
        """INSERT INTO batches
           (batch_code, point_id, recycler_id, battery_type, total_quantity, total_weight_kg, condition_summary, status, created_by, created_at, updated_at)
           VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
        batches,
    )

    batteries = [
        (1, 1, "Laptop", "Personal Laptop", "Depleted", 22, 11.0, ts(10)),
        (1, None, "Phone", "Smartphone", "Depleted", 20, 7.5, ts(10)),
        (2, None, "EV", "2-Wheeler EV", "Damaged", 6, 94.0, ts(5)),
        (3, 3, "Power Bank", "Consumer", "Intact", 28, 12.4, ts(3)),
        (4, None, "Phone", "Smartphone", "Swollen", 3, 0.4, ts(2)),
        (4, None, "Phone", "Tablet/Phone", "Depleted", 52, 7.8, ts(2)),
        (5, 5, "Laptop", "Workstation", "Depleted", 19, 9.5, ts(6)),
    ]
    conn.executemany(
        "INSERT INTO batteries (batch_id, request_id, type, source, condition, quantity, weight_kg, received_date) VALUES (?,?,?,?,?,?,?,?)",
        batteries,
    )

    shipments = [
        (1, 1, 6, "MH-12-EV-4091", "Ramesh Kulkarni", ts(7), ts(6), "delivered"),
        (2, 2, 7, "MH-12-HZ-8820", "Vikram Jadhav", ts(1), ts(0, -4), "in_transit"),
        (5, 1, 6, "MH-12-EV-4091", "Ramesh Kulkarni", ts(2), ts(1), "delivered"),
    ]
    conn.executemany(
        """INSERT INTO shipments
           (batch_id, pickup_point_id, destination_recycler_id, vehicle_no, driver_name, dispatch_date, eta_date, status)
           VALUES (?,?,?,?,?,?,?,?)""",
        shipments,
    )

    conn.execute(
        """INSERT INTO recycling_records
           (batch_id, recycler_id, process_date, recovery_method, material_recovered_kg, outcome, certificate_no)
           VALUES (?,?,?,?,?,?,?)""",
        (1, 6, ts(3), "Hydrometallurgical", 15.8, "94% Lithium, Cobalt & Nickel salts recovered safely", "CERT-LI-2026-001"),
    )

    audit_entries = [
        (1, "COLLECTED", 2, "Collected from Shivajinagar Hub", ts(10)),
        (1, "RECORDED", 2, "42 units logged (18.5 kg)", ts(9)),
        (1, "SORTED", 2, "Separated LiCoO2 & LiFePO4 cells", ts(8)),
        (1, "TRANSPORTED", 2, "Dispatched via MH-12-EV-4091", ts(7)),
        (1, "RECEIVED", 4, "Verified at Ranjangaon Plant", ts(6)),
        (1, "RECYCLED", 4, "Hydrometallurgical recovery completed (15.8 kg)", ts(3)),
        (2, "COLLECTED", 2, "EV modules isolated in safety crates", ts(5)),
        (2, "RECORDED", 2, "6 damaged EV modules logged", ts(4)),
        (2, "SORTED", 2, "Discharged & packed for hazardous transit", ts(3)),
        (2, "TRANSPORTED", 2, "In transit to Chakan E-Recycler", ts(1)),
        (3, "COLLECTED", 2, "Received at Viman Nagar Hub", ts(3)),
        (3, "RECORDED", 2, "28 power bank cells logged", ts(2)),
        (3, "SORTED", 2, "Ready for recycler dispatch", ts(1)),
        (4, "COLLECTED", 2, "Collected at PCMC Hub", ts(2)),
        (4, "RECORDED", 2, "3 swollen batteries quarantined", ts(2)),
        (5, "COLLECTED", 2, "Laptop batteries collected", ts(6)),
        (5, "RECORDED", 2, "19 cells weighed", ts(5)),
        (5, "SORTED", 2, "Sorted for Ranjangaon", ts(4)),
        (5, "TRANSPORTED", 2, "Dispatched via MH-12-EV-4091", ts(2)),
        (5, "RECEIVED", 4, "Unloaded at Ranjangaon Plant", ts(0, 6)),
    ]
    conn.executemany(
        "INSERT INTO audit_logs (batch_id, status, changed_by, remarks, timestamp) VALUES (?,?,?,?,?)",
        audit_entries,
    )
    conn.commit()
