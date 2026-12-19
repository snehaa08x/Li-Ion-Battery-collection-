import csv
import io
import json
import math
import mimetypes
import os
import re
import sqlite3
import sys
import threading
import time
import webbrowser
from datetime import datetime, timedelta
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from auth import create_token, verify_token
from db import WORKFLOW_STAGES, get_conn, hash_password, init_db, verify_password

FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))
STATE_COND = threading.Condition()
DATA_VERSION = 1


def notify_change():
    global DATA_VERSION
    with STATE_COND:
        DATA_VERSION += 1
        STATE_COND.notify_all()


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 2)


def rows_to_dicts(rows) -> list[dict]:
    return [dict(r) for r in rows]


class APIHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format, *args):
        # Compact server log
        print(f"[{self.log_date_time_string()}] {args[0]}")

    def _send_json(self, data, status=200):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_csv(self, filename: str, headers: list[str], rows: list[list]):
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(headers)
        writer.writerows(rows)
        body = buf.getvalue().encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/csv; charset=utf-8")
        self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def _current_user(self) -> dict | None:
        auth_header = self.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            return verify_token(auth_header[7:].strip())
        return None

    def _require_auth(self, roles: tuple[str, ...] | None = None) -> dict | None:
        user = self._current_user()
        if not user:
            self._send_json({"error": "Authentication required"}, 401)
            return None
        if roles and user["role"] not in roles:
            self._send_json({"error": f"Requires role: {', '.join(roles)}"}, 403)
            return None
        return user

    def _serve_static(self, path: str):
        rel = "index.html" if path in ("/", "") else path.lstrip("/")
        safe_path = os.path.abspath(os.path.join(FRONTEND_DIR, rel))
        if not safe_path.startswith(FRONTEND_DIR) or not os.path.isfile(safe_path):
            self.send_error(404, "Not Found")
            return
        mime, _ = mimetypes.guess_type(safe_path)
        with open(safe_path, "rb") as f:
            content = f.read()
        self.send_response(200)
        self.send_header("Content-Type", mime or "application/octet-stream")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    # ---------------- HTTP METHODS ----------------
    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if not path.startswith("/api/"):
            return self._serve_static(path)

        try:
            if path == "/api/health":
                return self._send_json({"status": "ok", "time": now_str()})

            if path == "/api/auth/me":
                user = self._require_auth()
                if user:
                    return self._send_json({"user": user})
                return

            if path == "/api/points":
                return self._get_points(qs)

            if path == "/api/requests":
                return self._get_requests(qs)

            if path == "/api/batches":
                return self._get_batches(qs)

            m = re.fullmatch(r"/api/batches/([^/]+)", path)
            if m:
                return self._get_batch_detail(m.group(1))

            if path == "/api/shipments":
                return self._get_shipments()

            if path == "/api/users":
                return self._get_users()

            if path == "/api/dashboard":
                return self._get_dashboard()

            if path == "/api/monitor/live":
                return self._get_live_monitor()

            if path == "/api/stream":
                return self._stream_events()

            if path == "/api/reports/csv":
                return self._export_csv(qs)

            self._send_json({"error": "Endpoint not found"}, 404)
        except Exception as exc:
            self._send_json({"error": str(exc)}, 500)

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            body = self._read_json()
            if path == "/api/auth/register":
                return self._register(body)
            if path == "/api/auth/login":
                return self._login(body)
            if path == "/api/points":
                res = self._create_point(body)
                notify_change()
                return res
            if path == "/api/requests":
                res = self._create_request(body)
                notify_change()
                return res
            if path == "/api/batches":
                res = self._create_batch(body)
                notify_change()
                return res
            if path == "/api/telemetry":
                res = self._ingest_telemetry(body)
                notify_change()
                return res
            self._send_json({"error": "Endpoint not found"}, 404)
        except json.JSONDecodeError:
            self._send_json({"error": "Invalid JSON body"}, 400)
        except Exception as exc:
            self._send_json({"error": str(exc)}, 500)

    def do_PATCH(self):
        path = urlparse(self.path).path
        try:
            body = self._read_json()
            if m := re.fullmatch(r"/api/points/(\d+)", path):
                res = self._update_point(int(m.group(1)), body)
                notify_change()
                return res
            if m := re.fullmatch(r"/api/requests/(\d+)", path):
                res = self._update_request(int(m.group(1)), body)
                notify_change()
                return res
            if m := re.fullmatch(r"/api/batches/(\d+)/status", path):
                res = self._advance_batch(int(m.group(1)), body)
                notify_change()
                return res
            if m := re.fullmatch(r"/api/users/(\d+)", path):
                res = self._update_user(int(m.group(1)), body)
                notify_change()
                return res
            self._send_json({"error": "Endpoint not found"}, 404)
        except json.JSONDecodeError:
            self._send_json({"error": "Invalid JSON body"}, 400)
        except Exception as exc:
            self._send_json({"error": str(exc)}, 500)

    # ---------------- HANDLERS ----------------
    def _register(self, body: dict):
        name = (body.get("name") or "").strip()
        email = (body.get("email") or "").strip().lower()
        password = body.get("password") or ""
        if not name or not email or len(password) < 4:
            return self._send_json({"error": "Name, valid email, and password (min 4 chars) required"}, 400)

        conn = get_conn()
        try:
            cur = conn.execute(
                "INSERT INTO users (name, email, password_hash, role, created_at) VALUES (?,?,?,?,?)",
                (name, email, hash_password(password), "citizen", now_str()),
            )
            conn.commit()
            user = dict(conn.execute("SELECT user_id, name, email, role, assigned_point_id FROM users WHERE user_id=?", (cur.lastrowid,)).fetchone())
            return self._send_json({"token": create_token(user), "user": user}, 201)
        except sqlite3.IntegrityError:
            return self._send_json({"error": "Email already registered"}, 409)
        finally:
            conn.close()

    def _login(self, body: dict):
        email = (body.get("email") or "").strip().lower()
        password = body.get("password") or ""
        conn = get_conn()
        row = conn.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        conn.close()
        if not row or not verify_password(password, row["password_hash"]):
            return self._send_json({"error": "Invalid email or password"}, 401)
        user = {
            "user_id": row["user_id"],
            "name": row["name"],
            "email": row["email"],
            "role": row["role"],
            "assigned_point_id": row["assigned_point_id"],
        }
        return self._send_json({"token": create_token(user), "user": user})

    def _get_points(self, qs: dict):
        conn = get_conn()
        rows = rows_to_dicts(conn.execute("SELECT * FROM collection_points ORDER BY point_id").fetchall())
        conn.close()

        lat_s = qs.get("lat", [None])[0]
        lng_s = qs.get("lng", [None])[0]
        status_filter = qs.get("status", [None])[0]
        ptype = qs.get("type", [None])[0]

        if status_filter:
            rows = [r for r in rows if r["status"] == status_filter]
        if ptype:
            rows = [r for r in rows if r["point_type"] == ptype]

        if lat_s and lng_s:
            try:
                ulat, ulng = float(lat_s), float(lng_s)
                for r in rows:
                    r["distance_km"] = haversine_km(ulat, ulng, r["latitude"], r["longitude"])
                rows.sort(key=lambda x: x["distance_km"])
            except ValueError:
                pass

        return self._send_json({"points": rows})

    def _create_point(self, body: dict):
        if not self._require_auth(("admin",)):
            return
        required = ("name", "point_type", "address", "latitude", "longitude")
        if not all(k in body and str(body[k]).strip() != "" for k in required):
            return self._send_json({"error": "Missing required location fields"}, 400)

        conn = get_conn()
        cur = conn.execute(
            """INSERT INTO collection_points
               (name, point_type, address, latitude, longitude, capacity_kg, current_load_kg, coverage_radius_km, status, contact_phone)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (
                body["name"].strip(),
                body["point_type"],
                body["address"].strip(),
                float(body["latitude"]),
                float(body["longitude"]),
                float(body.get("capacity_kg", 500)),
                0.0,
                float(body.get("coverage_radius_km", 5.0)),
                body.get("status", "active"),
                body.get("contact_phone", ""),
            ),
        )
        conn.commit()
        point = dict(conn.execute("SELECT * FROM collection_points WHERE point_id=?", (cur.lastrowid,)).fetchone())
        conn.close()
        return self._send_json({"point": point}, 201)

    def _update_point(self, point_id: int, body: dict):
        if not self._require_auth(("admin", "staff")):
            return
        conn = get_conn()
        existing = conn.execute("SELECT * FROM collection_points WHERE point_id=?", (point_id,)).fetchone()
        if not existing:
            conn.close()
            return self._send_json({"error": "Point not found"}, 404)

        status = body.get("status", existing["status"])
        if status not in ("active", "full", "maintenance"):
            conn.close()
            return self._send_json({"error": "Invalid facility status"}, 400)
        load = float(body.get("current_load_kg", existing["current_load_kg"]))
        cap = float(body.get("capacity_kg", existing["capacity_kg"]))
        radius = float(body.get("coverage_radius_km", existing["coverage_radius_km"]))
        conn.execute(
            "UPDATE collection_points SET status=?, current_load_kg=?, capacity_kg=?, coverage_radius_km=? WHERE point_id=?",
            (status, load, cap, radius, point_id),
        )
        conn.commit()
        updated = dict(conn.execute("SELECT * FROM collection_points WHERE point_id=?", (point_id,)).fetchone())
        conn.close()
        return self._send_json({"point": updated})

    def _get_requests(self, qs: dict):
        user = self._require_auth()
        if not user:
            return
        conn = get_conn()
        sql = """
            SELECT r.*, u.name AS user_name, u.email AS user_email,
                   p.name AS point_name, p.address AS point_address, p.latitude, p.longitude,
                   b.batch_code, b.status AS batch_status
            FROM collection_requests r
            JOIN users u ON r.user_id = u.user_id
            JOIN collection_points p ON r.point_id = p.point_id
            LEFT JOIN batteries bt ON bt.request_id = r.request_id
            LEFT JOIN batches b ON bt.batch_id = b.batch_id
        """
        params = []
        if user["role"] == "citizen":
            sql += " WHERE r.user_id = ?"
            params.append(user["user_id"])
        sql += " ORDER BY r.request_id DESC"
        rows = rows_to_dicts(conn.execute(sql, params).fetchall())
        conn.close()
        return self._send_json({"requests": rows})

    def _create_request(self, body: dict):
        user = self._require_auth()
        if not user:
            return
        try:
            point_id = int(body["point_id"])
            quantity = int(body["quantity"])
            weight_kg = float(body.get("weight_kg", round(quantity * 0.35, 2)))
        except (KeyError, ValueError, TypeError):
            return self._send_json({"error": "Valid point_id and quantity required"}, 400)

        if quantity <= 0:
            return self._send_json({"error": "Quantity must be positive"}, 400)

        conn = get_conn()
        pt = conn.execute("SELECT * FROM collection_points WHERE point_id=?", (point_id,)).fetchone()
        if not pt or pt["point_type"] != "collection_centre":
            conn.close()
            return self._send_json({"error": "Selected location is not a valid collection centre"}, 400)

        cur = conn.execute(
            """INSERT INTO collection_requests
               (user_id, point_id, battery_type, source, condition, quantity, weight_kg, status, notes, created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (
                user["user_id"],
                point_id,
                body.get("battery_type", "Phone"),
                body.get("source", "Personal Device"),
                body.get("condition", "Depleted"),
                quantity,
                weight_kg,
                "pending",
                body.get("notes", "").strip(),
                now_str(),
            ),
        )
        conn.commit()
        req = dict(conn.execute("SELECT * FROM collection_requests WHERE request_id=?", (cur.lastrowid,)).fetchone())
        conn.close()
        return self._send_json({"request": req}, 201)

    def _update_request(self, request_id: int, body: dict):
        if not self._require_auth(("staff", "admin")):
            return
        status = body.get("status")
        if status not in ("pending", "approved", "collected", "rejected"):
            return self._send_json({"error": "Invalid request status"}, 400)
        conn = get_conn()
        res = conn.execute("UPDATE collection_requests SET status=? WHERE request_id=?", (status, request_id))
        conn.commit()
        if res.rowcount == 0:
            conn.close()
            return self._send_json({"error": "Request not found"}, 404)
        row = dict(conn.execute("SELECT * FROM collection_requests WHERE request_id=?", (request_id,)).fetchone())
        conn.close()
        return self._send_json({"request": row})

    def _get_batches(self, qs: dict):
        conn = get_conn()
        sql = """
            SELECT b.*,
                   cp.name AS point_name, cp.latitude AS point_lat, cp.longitude AS point_lng,
                   rp.name AS recycler_name, rp.latitude AS recycler_lat, rp.longitude AS recycler_lng,
                   u.name AS created_by_name
            FROM batches b
            JOIN collection_points cp ON b.point_id = cp.point_id
            LEFT JOIN collection_points rp ON b.recycler_id = rp.point_id
            JOIN users u ON b.created_by = u.user_id
        """
        clauses, params = [], []
        if status := qs.get("status", [None])[0]:
            clauses.append("b.status = ?")
            params.append(status)
        if q := qs.get("q", [None])[0]:
            like = f"%{q.strip()}%"
            clauses.append("(b.batch_code LIKE ? OR b.battery_type LIKE ? OR cp.name LIKE ?)")
            params.extend([like, like, like])
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY b.batch_id DESC"
        rows = rows_to_dicts(conn.execute(sql, params).fetchall())
        conn.close()
        return self._send_json({"batches": rows})

    def _get_batch_detail(self, identifier: str):
        conn = get_conn()
        if identifier.isdigit():
            batch = conn.execute(
                """SELECT b.*, cp.name AS point_name, cp.address AS point_address, cp.latitude AS point_lat, cp.longitude AS point_lng,
                          rp.name AS recycler_name, rp.address AS recycler_address, rp.latitude AS recycler_lat, rp.longitude AS recycler_lng
                   FROM batches b
                   JOIN collection_points cp ON b.point_id = cp.point_id
                   LEFT JOIN collection_points rp ON b.recycler_id = rp.point_id
                   WHERE b.batch_id = ?""",
                (int(identifier),),
            ).fetchone()
        else:
            batch = conn.execute(
                """SELECT b.*, cp.name AS point_name, cp.address AS point_address, cp.latitude AS point_lat, cp.longitude AS point_lng,
                          rp.name AS recycler_name, rp.address AS recycler_address, rp.latitude AS recycler_lat, rp.longitude AS recycler_lng
                   FROM batches b
                   JOIN collection_points cp ON b.point_id = cp.point_id
                   LEFT JOIN collection_points rp ON b.recycler_id = rp.point_id
                   WHERE UPPER(b.batch_code) = UPPER(?)""",
                (identifier.strip(),),
            ).fetchone()

        if not batch:
            conn.close()
            return self._send_json({"error": "Batch not found"}, 404)

        bid = batch["batch_id"]
        batteries = rows_to_dicts(conn.execute("SELECT * FROM batteries WHERE batch_id=?", (bid,)).fetchall())
        shipment = conn.execute(
            """SELECT s.*, pp.name AS pickup_name, dr.name AS destination_name
               FROM shipments s
               JOIN collection_points pp ON s.pickup_point_id = pp.point_id
               JOIN collection_points dr ON s.destination_recycler_id = dr.point_id
               WHERE s.batch_id = ?""",
            (bid,),
        ).fetchone()
        recycling = conn.execute(
            """SELECT rr.*, rp.name AS recycler_name
               FROM recycling_records rr
               JOIN collection_points rp ON rr.recycler_id = rp.point_id
               WHERE rr.batch_id = ?""",
            (bid,),
        ).fetchone()
        audit_logs = rows_to_dicts(
            conn.execute(
                """SELECT a.*, u.name AS user_name, u.role AS user_role
                   FROM audit_logs a
                   JOIN users u ON a.changed_by = u.user_id
                   WHERE a.batch_id = ?
                   ORDER BY a.log_id ASC""",
                (bid,),
            ).fetchall()
        )
        conn.close()
        return self._send_json(
            {
                "batch": dict(batch),
                "batteries": batteries,
                "shipment": dict(shipment) if shipment else None,
                "recycling_record": dict(recycling) if recycling else None,
                "audit_logs": audit_logs,
            }
        )

    def _create_batch(self, body: dict):
        user = self._require_auth(("staff", "admin"))
        if not user:
            return
        try:
            point_id = int(body["point_id"])
            total_qty = int(body["total_quantity"])
            total_wt = float(body["total_weight_kg"])
        except (KeyError, ValueError, TypeError):
            return self._send_json({"error": "Valid point_id, total_quantity, total_weight_kg required"}, 400)

        battery_type = (body.get("battery_type") or "Mixed Li-Ion").strip()
        source = (body.get("source") or "Collection Drop-off").strip()
        condition = (body.get("condition_summary") or "Depleted").strip()
        request_id = body.get("request_id")
        ts = now_str()

        conn = get_conn()
        next_num = conn.execute("SELECT COALESCE(MAX(batch_id), 0) + 1 FROM batches").fetchone()[0]
        batch_code = f"BAT-{datetime.now().year}-{next_num:03d}"

        cur = conn.execute(
            """INSERT INTO batches
               (batch_code, point_id, recycler_id, battery_type, total_quantity, total_weight_kg, condition_summary, status, created_by, created_at, updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (batch_code, point_id, None, battery_type, total_qty, total_wt, condition, "RECORDED", user["user_id"], ts, ts),
        )
        batch_id = cur.lastrowid

        conn.execute(
            "INSERT INTO batteries (batch_id, request_id, type, source, condition, quantity, weight_kg, received_date) VALUES (?,?,?,?,?,?,?,?)",
            (batch_id, request_id, battery_type, source, condition, total_qty, total_wt, ts),
        )
        if request_id:
            conn.execute("UPDATE collection_requests SET status='collected' WHERE request_id=?", (int(request_id),))

        conn.execute(
            "UPDATE collection_points SET current_load_kg = current_load_kg + ? WHERE point_id=?",
            (total_wt, point_id),
        )
        conn.execute(
            "INSERT INTO audit_logs (batch_id, status, changed_by, remarks, timestamp) VALUES (?,?,?,?,?)",
            (batch_id, "COLLECTED", user["user_id"], f"Collected {total_qty} units at point #{point_id}", ts),
        )
        conn.execute(
            "INSERT INTO audit_logs (batch_id, status, changed_by, remarks, timestamp) VALUES (?,?,?,?,?)",
            (batch_id, "RECORDED", user["user_id"], body.get("remarks") or f"Batch {batch_code} logged ({total_wt} kg)", ts),
        )
        conn.commit()
        batch = dict(conn.execute("SELECT * FROM batches WHERE batch_id=?", (batch_id,)).fetchone())
        conn.close()
        return self._send_json({"batch": batch}, 201)

    def _advance_batch(self, batch_id: int, body: dict):
        user = self._require_auth(("staff", "recycler", "admin"))
        if not user:
            return
        new_status = body.get("status")
        if new_status not in WORKFLOW_STAGES:
            return self._send_json({"error": "Invalid lifecycle status"}, 400)

        conn = get_conn()
        batch = conn.execute("SELECT * FROM batches WHERE batch_id=?", (batch_id,)).fetchone()
        if not batch:
            conn.close()
            return self._send_json({"error": "Batch not found"}, 404)

        cur_idx = WORKFLOW_STAGES.index(batch["status"])
        new_idx = WORKFLOW_STAGES.index(new_status)
        if new_idx != cur_idx + 1:
            conn.close()
            return self._send_json(
                {"error": f"Must advance sequentially from {batch['status']} to {WORKFLOW_STAGES[min(cur_idx+1, 5)]}"},
                400,
            )

        # Role enforcement per lifecycle transition
        if new_status in ("SORTED", "TRANSPORTED") and user["role"] not in ("staff", "admin"):
            conn.close()
            return self._send_json({"error": "Only Collection Staff or Admin can sort/dispatch batches"}, 403)
        if new_status in ("RECEIVED", "RECYCLED") and user["role"] not in ("recycler", "admin"):
            conn.close()
            return self._send_json({"error": "Only Authorized Recycler or Admin can receive/recycle batches"}, 403)

        ts = now_str()
        recycler_id = batch["recycler_id"]
        remarks = (body.get("remarks") or "").strip()

        if new_status == "TRANSPORTED":
            recycler_id = int(body.get("recycler_id") or 0)
            if not recycler_id:
                conn.close()
                return self._send_json({"error": "Destination authorized recycler_id is required for dispatch"}, 400)
            vehicle_no = (body.get("vehicle_no") or "MH-12-EV-9001").strip()
            driver_name = (body.get("driver_name") or "Assigned Driver").strip()
            eta = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")
            conn.execute(
                """INSERT INTO shipments
                   (batch_id, pickup_point_id, destination_recycler_id, vehicle_no, driver_name, dispatch_date, eta_date, status)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (batch_id, batch["point_id"], recycler_id, vehicle_no, driver_name, ts, eta, "in_transit"),
            )
            conn.execute(
                "UPDATE collection_points SET current_load_kg = MAX(0, current_load_kg - ?) WHERE point_id=?",
                (batch["total_weight_kg"], batch["point_id"]),
            )
            remarks = remarks or f"Dispatched via {vehicle_no} ({driver_name})"

        elif new_status == "RECEIVED":
            conn.execute("UPDATE shipments SET status='delivered' WHERE batch_id=?", (batch_id,))
            if recycler_id:
                conn.execute(
                    "UPDATE collection_points SET current_load_kg = current_load_kg + ? WHERE point_id=?",
                    (batch["total_weight_kg"], recycler_id),
                )
            remarks = remarks or "Received and verified at authorized recycling facility"

        elif new_status == "RECYCLED":
            method = (body.get("recovery_method") or "Hydrometallurgical").strip()
            recovered_kg = float(body.get("material_recovered_kg") or round(batch["total_weight_kg"] * 0.82, 2))
            outcome = (body.get("outcome") or "Lithium, Cobalt, Nickel & Copper safely recovered").strip()
            cert_no = f"CERT-LI-{datetime.now().year}-{batch_id:03d}"
            target_recycler = recycler_id or user.get("assigned_point_id") or 6
            conn.execute(
                """INSERT INTO recycling_records
                   (batch_id, recycler_id, process_date, recovery_method, material_recovered_kg, outcome, certificate_no)
                   VALUES (?,?,?,?,?,?,?)""",
                (batch_id, target_recycler, ts, method, recovered_kg, outcome, cert_no),
            )
            conn.execute(
                "UPDATE collection_points SET current_load_kg = MAX(0, current_load_kg - ?) WHERE point_id=?",
                (batch["total_weight_kg"], target_recycler),
            )
            remarks = remarks or f"{method}: {recovered_kg} kg recovered ({cert_no})"

        conn.execute(
            "UPDATE batches SET status=?, recycler_id=?, updated_at=? WHERE batch_id=?",
            (new_status, recycler_id, ts, batch_id),
        )
        conn.execute(
            "INSERT INTO audit_logs (batch_id, status, changed_by, remarks, timestamp) VALUES (?,?,?,?,?)",
            (batch_id, new_status, user["user_id"], remarks or f"Status updated to {new_status}", ts),
        )
        conn.commit()
        updated = dict(conn.execute("SELECT * FROM batches WHERE batch_id=?", (batch_id,)).fetchone())
        conn.close()
        return self._send_json({"batch": updated})

    def _get_shipments(self):
        conn = get_conn()
        rows = rows_to_dicts(
            conn.execute(
                """SELECT s.*, b.batch_code, b.battery_type, b.total_quantity, b.total_weight_kg, b.status AS batch_status,
                          pp.name AS pickup_name, pp.latitude AS pickup_lat, pp.longitude AS pickup_lng,
                          dr.name AS destination_name, dr.latitude AS dest_lat, dr.longitude AS dest_lng
                   FROM shipments s
                   JOIN batches b ON s.batch_id = b.batch_id
                   JOIN collection_points pp ON s.pickup_point_id = pp.point_id
                   JOIN collection_points dr ON s.destination_recycler_id = dr.point_id
                   ORDER BY s.shipment_id DESC"""
            ).fetchall()
        )
        conn.close()
        return self._send_json({"shipments": rows})

    def _get_users(self):
        if not self._require_auth(("admin",)):
            return
        conn = get_conn()
        rows = rows_to_dicts(
            conn.execute("SELECT user_id, name, email, role, assigned_point_id, created_at FROM users ORDER BY user_id").fetchall()
        )
        conn.close()
        return self._send_json({"users": rows})

    def _update_user(self, user_id: int, body: dict):
        if not self._require_auth(("admin",)):
            return
        role = body.get("role")
        if role not in ("citizen", "staff", "admin", "recycler"):
            return self._send_json({"error": "Invalid role"}, 400)
        conn = get_conn()
        conn.execute("UPDATE users SET role=? WHERE user_id=?", (role, user_id))
        conn.commit()
        user = dict(conn.execute("SELECT user_id, name, email, role, assigned_point_id FROM users WHERE user_id=?", (user_id,)).fetchone())
        conn.close()
        return self._send_json({"user": user})

    def _get_dashboard(self):
        conn = get_conn()
        totals = dict(
            conn.execute(
                """SELECT
                   (SELECT COUNT(*) FROM batches) AS total_batches,
                   (SELECT COALESCE(SUM(total_quantity),0) FROM batches) AS total_batteries,
                   (SELECT COALESCE(SUM(total_weight_kg),0) FROM batches) AS total_weight_kg,
                   (SELECT COALESCE(SUM(material_recovered_kg),0) FROM recycling_records) AS total_recovered_kg,
                   (SELECT COUNT(*) FROM collection_requests WHERE status='pending') AS pending_requests,
                   (SELECT COUNT(*) FROM shipments WHERE status='in_transit') AS active_shipments,
                   (SELECT COUNT(*) FROM collection_points WHERE point_type='collection_centre') AS collection_centres,
                   (SELECT COUNT(*) FROM collection_points WHERE point_type='authorized_recycler') AS recyclers"""
            ).fetchone()
        )
        status_counts = rows_to_dicts(
            conn.execute("SELECT status, COUNT(*) AS count, COALESCE(SUM(total_weight_kg),0) AS weight_kg FROM batches GROUP BY status").fetchall()
        )
        by_type = rows_to_dicts(
            conn.execute("SELECT type, SUM(quantity) AS quantity, ROUND(SUM(weight_kg),2) AS weight_kg FROM batteries GROUP BY type ORDER BY weight_kg DESC").fetchall()
        )
        by_point = rows_to_dicts(
            conn.execute(
                """SELECT cp.point_id, cp.name, cp.current_load_kg, cp.capacity_kg, cp.status,
                          COUNT(b.batch_id) AS batch_count, COALESCE(SUM(b.total_weight_kg),0) AS collected_kg
                   FROM collection_points cp
                   LEFT JOIN batches b ON cp.point_id = b.point_id
                   WHERE cp.point_type = 'collection_centre'
                   GROUP BY cp.point_id
                   ORDER BY collected_kg DESC"""
            ).fetchall()
        )

        # Operational alerts & flags
        alerts = []
        for p in by_point:
            pct = (p["current_load_kg"] / p["capacity_kg"] * 100) if p["capacity_kg"] else 0
            if p["status"] == "full" or pct >= 85:
                alerts.append({"level": "danger", "title": f"High Load at {p['name']}", "detail": f"{p['current_load_kg']:.0f}/{p['capacity_kg']:.0f} kg ({pct:.0f}% capacity)"})
        if totals["pending_requests"] > 0:
            alerts.append({"level": "warning", "title": f"{totals['pending_requests']} Pending Collection Request(s)", "detail": "Awaiting staff review and pickup scheduling"})
        swollen_cnt = conn.execute("SELECT COALESCE(SUM(quantity),0) FROM collection_requests WHERE condition IN ('Swollen','Damaged') AND status='pending'").fetchone()[0]
        if swollen_cnt > 0:
            alerts.append({"level": "danger", "title": f"{swollen_cnt} Hazardous (Swollen/Damaged) Unit(s) Pending", "detail": "Prioritize thermal-safe pickup dispatch"})

        recycling_records = rows_to_dicts(
            conn.execute(
                """SELECT rr.*, b.batch_code, b.total_weight_kg AS input_weight_kg, rp.name AS recycler_name
                   FROM recycling_records rr
                   JOIN batches b ON rr.batch_id = b.batch_id
                   JOIN collection_points rp ON rr.recycler_id = rp.point_id
                   ORDER BY rr.record_id DESC"""
            ).fetchall()
        )

        conn.close()
        return self._send_json(
            {
                "totals": totals,
                "status_counts": status_counts,
                "by_type": by_type,
                "by_point": by_point,
                "alerts": alerts,
                "recycling_records": recycling_records,
            }
        )

    def _ingest_telemetry(self, body: dict):
        try:
            point_id = int(body["point_id"])
            temp_c = float(body["temperature_c"])
            humidity_pct = float(body.get("humidity_pct", 45.0))
            gas_ppm = int(body.get("gas_ppm", 120))
        except (KeyError, ValueError, TypeError):
            return self._send_json({"error": "Valid point_id and temperature_c are required"}, 400)

        source_tag = (body.get("source_tag") or "Live-Sensor-Input").strip()[:40]
        ts = now_str()

        conn = get_conn()
        pt = conn.execute("SELECT * FROM collection_points WHERE point_id=?", (point_id,)).fetchone()
        if not pt:
            conn.close()
            return self._send_json({"error": "Facility point_id not found"}, 404)

        load_kg = float(body["load_kg"]) if body.get("load_kg") not in (None, "") else pt["current_load_kg"]
        if temp_c >= 45 or gas_ppm >= 400:
            safety = "CRITICAL"
        elif temp_c >= 36 or gas_ppm >= 280:
            safety = "WARM"
        else:
            safety = "NORMAL"

        cur = conn.execute(
            """INSERT INTO telemetry_readings
               (point_id, load_kg, temperature_c, humidity_pct, gas_ppm, safety_status, source_tag, recorded_at)
               VALUES (?,?,?,?,?,?,?,?)""",
            (point_id, load_kg, temp_c, humidity_pct, gas_ppm, safety, source_tag, ts),
        )
        new_status = "full" if load_kg >= pt["capacity_kg"] else pt["status"]
        if pt["status"] == "full" and load_kg < pt["capacity_kg"] * 0.9:
            new_status = "active"
        conn.execute(
            "UPDATE collection_points SET current_load_kg=?, status=? WHERE point_id=?",
            (load_kg, new_status, point_id),
        )
        conn.commit()
        reading = dict(conn.execute("SELECT * FROM telemetry_readings WHERE reading_id=?", (cur.lastrowid,)).fetchone())
        conn.close()
        return self._send_json({"reading": reading, "facility_status": new_status}, 201)

    def _build_live_snapshot(self) -> dict:
        conn = get_conn()
        hubs = rows_to_dicts(
            conn.execute(
                """SELECT p.*,
                          tr.temperature_c, tr.humidity_pct, tr.gas_ppm, tr.safety_status,
                          tr.source_tag, tr.recorded_at AS last_reading_at
                   FROM collection_points p
                   LEFT JOIN telemetry_readings tr ON tr.reading_id = (
                       SELECT MAX(r2.reading_id) FROM telemetry_readings r2 WHERE r2.point_id = p.point_id
                   )
                   ORDER BY p.point_id"""
            ).fetchall()
        )
        for h in hubs:
            h["fill_pct"] = round((h["current_load_kg"] / h["capacity_kg"] * 100), 1) if h["capacity_kg"] else 0.0

        recent_readings = rows_to_dicts(
            conn.execute(
                """SELECT tr.*, p.name AS point_name
                   FROM telemetry_readings tr
                   JOIN collection_points p ON tr.point_id = p.point_id
                   ORDER BY tr.reading_id DESC LIMIT 20"""
            ).fetchall()
        )

        # Unified live operational & telemetry feed
        audit_events = rows_to_dicts(
            conn.execute(
                """SELECT 'BATCH' AS kind, b.batch_code || ' → ' || a.status AS title,
                          a.remarks || ' (' || u.name || ')' AS detail, a.timestamp AS ts
                   FROM audit_logs a
                   JOIN batches b ON a.batch_id = b.batch_id
                   JOIN users u ON a.changed_by = u.user_id
                   ORDER BY a.log_id DESC LIMIT 10"""
            ).fetchall()
        )
        req_events = rows_to_dicts(
            conn.execute(
                """SELECT 'REQUEST' AS kind, 'Req #' || r.request_id || ' (' || UPPER(r.status) || ')' AS title,
                          r.quantity || 'x ' || r.battery_type || ' [' || r.condition || '] at ' || p.name AS detail,
                          r.created_at AS ts
                   FROM collection_requests r
                   JOIN collection_points p ON r.point_id = p.point_id
                   ORDER BY r.request_id DESC LIMIT 8"""
            ).fetchall()
        )
        tel_events = rows_to_dicts(
            conn.execute(
                """SELECT 'TELEMETRY' AS kind, p.name || ' [' || tr.safety_status || ']' AS title,
                          ROUND(tr.load_kg,1) || ' kg • ' || ROUND(tr.temperature_c,1) || '°C • ' || tr.gas_ppm || ' ppm (' || tr.source_tag || ')' AS detail,
                          tr.recorded_at AS ts
                   FROM telemetry_readings tr
                   JOIN collection_points p ON tr.point_id = p.point_id
                   ORDER BY tr.reading_id DESC LIMIT 10"""
            ).fetchall()
        )
        activity_feed = sorted(audit_events + req_events + tel_events, key=lambda x: x["ts"], reverse=True)[:18]

        live_alerts = []
        for h in hubs:
            if h.get("safety_status") == "CRITICAL":
                live_alerts.append({"level": "danger", "title": f"Thermal/Gas Hazard at {h['name']}", "detail": f"{h['temperature_c']}°C, {h['gas_ppm']} ppm gas detected"})
            elif h.get("safety_status") == "WARM":
                live_alerts.append({"level": "warning", "title": f"Elevated Temp at {h['name']}", "detail": f"{h['temperature_c']}°C • {h['gas_ppm']} ppm"})
            if h["status"] == "full" or h["fill_pct"] >= 85:
                live_alerts.append({"level": "danger", "title": f"Capacity Alert: {h['name']}", "detail": f"{h['current_load_kg']:.1f}/{h['capacity_kg']:.0f} kg ({h['fill_pct']}%)"})

        temps = [h["temperature_c"] for h in hubs if h.get("temperature_c") is not None]
        metrics = {
            "server_time": now_str(),
            "data_version": DATA_VERSION,
            "avg_temp_c": round(sum(temps) / len(temps), 1) if temps else 0.0,
            "critical_hubs": sum(1 for h in hubs if h.get("safety_status") == "CRITICAL"),
            "active_shipments": conn.execute("SELECT COUNT(*) FROM shipments WHERE status='in_transit'").fetchone()[0],
            "pending_requests": conn.execute("SELECT COUNT(*) FROM collection_requests WHERE status='pending'").fetchone()[0],
            "total_readings": conn.execute("SELECT COUNT(*) FROM telemetry_readings").fetchone()[0],
        }
        conn.close()
        return {
            "metrics": metrics,
            "hubs": hubs,
            "recent_readings": recent_readings,
            "activity_feed": activity_feed,
            "live_alerts": live_alerts,
        }

    def _get_live_monitor(self):
        return self._send_json(self._build_live_snapshot())

    def _stream_events(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.end_headers()

        last_ver = -1
        try:
            while True:
                with STATE_COND:
                    if DATA_VERSION == last_ver:
                        STATE_COND.wait(timeout=5.0)
                    current_ver = DATA_VERSION

                if current_ver != last_ver:
                    last_ver = current_ver
                    payload = json.dumps(self._build_live_snapshot())
                    self.wfile.write(f"event: update\ndata: {payload}\n\n".encode("utf-8"))
                else:
                    heartbeat = json.dumps({"server_time": now_str(), "data_version": current_ver})
                    self.wfile.write(f"event: ping\ndata: {heartbeat}\n\n".encode("utf-8"))
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass

    def _export_csv(self, qs: dict):
        rtype = qs.get("type", ["batches"])[0]
        conn = get_conn()
        if rtype == "telemetry":
            rows = conn.execute(
                """SELECT tr.reading_id, p.name, tr.load_kg, tr.temperature_c, tr.humidity_pct, tr.gas_ppm, tr.safety_status, tr.source_tag, tr.recorded_at
                   FROM telemetry_readings tr
                   JOIN collection_points p ON tr.point_id = p.point_id
                   ORDER BY tr.reading_id DESC"""
            ).fetchall()
            conn.close()
            return self._send_csv(
                "live_telemetry_report.csv",
                ["Reading ID", "Facility", "Load (kg)", "Temperature (C)", "Humidity (%)", "Gas (ppm)", "Safety Status", "Source", "Recorded At"],
                [list(r) for r in rows],
            )
        if rtype == "requests":
            rows = conn.execute(
                """SELECT r.request_id, u.name, p.name, r.battery_type, r.source, r.condition, r.quantity, r.weight_kg, r.status, r.created_at
                   FROM collection_requests r
                   JOIN users u ON r.user_id = u.user_id
                   JOIN collection_points p ON r.point_id = p.point_id
                   ORDER BY r.request_id DESC"""
            ).fetchall()
            conn.close()
            return self._send_csv(
                "collection_requests_report.csv",
                ["Request ID", "Citizen", "Collection Point", "Battery Type", "Source", "Condition", "Quantity", "Weight (kg)", "Status", "Created At"],
                [list(r) for r in rows],
            )
        if rtype == "recycling":
            rows = conn.execute(
                """SELECT rr.record_id, b.batch_code, rp.name, rr.process_date, rr.recovery_method, b.total_weight_kg, rr.material_recovered_kg, rr.outcome, rr.certificate_no
                   FROM recycling_records rr
                   JOIN batches b ON rr.batch_id = b.batch_id
                   JOIN collection_points rp ON rr.recycler_id = rp.point_id
                   ORDER BY rr.record_id DESC"""
            ).fetchall()
            conn.close()
            return self._send_csv(
                "recycling_outcomes_report.csv",
                ["Record ID", "Batch Code", "Recycler", "Process Date", "Method", "Input Weight (kg)", "Recovered (kg)", "Outcome", "Certificate"],
                [list(r) for r in rows],
            )

        rows = conn.execute(
            """SELECT b.batch_code, cp.name, COALESCE(rp.name,'Unassigned'), b.battery_type, b.total_quantity, b.total_weight_kg, b.condition_summary, b.status, b.created_at, b.updated_at
               FROM batches b
               JOIN collection_points cp ON b.point_id = cp.point_id
               LEFT JOIN collection_points rp ON b.recycler_id = rp.point_id
               ORDER BY b.batch_id DESC"""
        ).fetchall()
        conn.close()
        return self._send_csv(
            "battery_batches_report.csv",
            ["Batch Code", "Collection Point", "Recycler", "Battery Type", "Quantity", "Weight (kg)", "Condition", "Status", "Created At", "Updated At"],
            [list(r) for r in rows],
        )


class ReusableThreadingHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True


def run_server(port: int = 8000, open_browser: bool = False):
    init_db()
    server = ReusableThreadingHTTPServer(("127.0.0.1", port), APIHandler)
    url = f"http://127.0.0.1:{port}"
    print(f"Lithium-Ion Battery Tracking System running at {url}")
    if open_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
        server.server_close()


if __name__ == "__main__":
    run_server(
        int(os.environ.get("PORT", 8000)),
        open_browser=("--open" in sys.argv),
    )
