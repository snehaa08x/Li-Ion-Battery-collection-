"""Li-Ion Track portfolio demo. Run with the existing Render Blueprint."""
import os
import re
import secrets
import shutil
import sys
import tempfile
import threading
import time
from contextlib import contextmanager
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import urlparse

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root / "backend"))
if not os.environ.get("LIION_SECRET_KEY"):
    raise SystemExit("Set LIION_SECRET_KEY.")
import app
import db

roles = {"citizen", "staff", "recycler", "admin"}
local = threading.local()
lock = threading.Lock()
sessions = {}
cookie_name = "liion_demo_session"
work = tempfile.TemporaryDirectory()
base = Path(work.name)
seed = base / "sample.db"
db.DB_PATH = str(seed)
db.init_db()
conn = db.get_conn()
with conn:
    for row in conn.execute("SELECT user_id FROM users").fetchall():
        conn.execute("UPDATE users SET password_hash=? WHERE user_id=?",
                     (db.hash_password(secrets.token_urlsafe(32)), row[0]))
conn.close()

# A request and its live stream always use the same private SQLite copy.
class RequestDatabase:
    def __fspath__(self):
        return str(local.path)

db.DB_PATH = RequestDatabase()

@contextmanager
def workspace(key):
    with lock:
        now = time.monotonic()
        for old, (seen, active) in list(sessions.items()):
            if not active and now - seen > 3600:
                sessions.pop(old)
                (base / old).unlink(missing_ok=True)
        if key not in sessions:
            if len(sessions) >= 256:
                idle = [(seen, k) for k, (seen, n) in sessions.items() if not n]
                if not idle:
                    raise RuntimeError("All demo spaces are busy")
                old = min(idle)[1]
                sessions.pop(old)
                (base / old).unlink(missing_ok=True)
            key = secrets.token_hex(24)
            shutil.copyfile(seed, base / key)
            sessions[key] = [now, 0]
        sessions[key][1] += 1
        local.path = base / key
    try:
        yield key
    finally:
        del local.path
        with lock:
            sessions[key][0] = time.monotonic()
            sessions[key][1] -= 1

public = base / "public"
public.mkdir()
app.FRONTEND_DIR = str(public)
for filename in ("index.html", "styles.css", "app.js"):
    content = (root / "frontend" / filename).read_text(encoding="utf-8")
    if filename == "index.html":
        start = content.index('<h3 id="authModalTitle">')
        end = content.index('<!-- WORKFLOW ACTION MODAL -->', start)
        content = content[:start] + """
        <h3 id="authModalTitle">Choose a demo role</h3>
        <button class="btn-icon" id="closeAuthBtn" aria-label="Close">✕</button>
      </div>
      <div class="demo-box">
        <div class="demo-grid">
          <button class="btn btn-sm btn-outline demo-login" data-role="citizen">Citizen</button>
          <button class="btn btn-sm btn-outline demo-login" data-role="staff">Collection Staff</button>
          <button class="btn btn-sm btn-outline demo-login" data-role="recycler">Recycler</button>
          <button class="btn btn-sm btn-outline demo-login" data-role="admin">Admin</button>
        </div>
      </div>
    </div>
  </div>
  """ + content[end:]
    if filename == "styles.css":
        content += """

.demo-grid {grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
.demo-grid .demo-login {white-space:normal;min-height:42px}
#authModal .modal-card {max-height:90vh;overflow-y:auto}
"""
    if filename == "app.js":
        content = content.replace('Sign In / Demo', 'Try Demo')
        start = content.index('function initAuthEvents()')
        end = content.index('function setSession(', start)
        content = content[:start] + """
function initAuthEvents() {
  $("#closeAuthBtn").onclick = () => $("#authModal").classList.add("hidden");
  $$(".demo-login").forEach(btn => {
    btn.onclick = async () => {
      btn.disabled = true;
      try {
        const result = await api("/api/auth/login", {
          method: "POST", body: JSON.stringify({role: btn.dataset.role})
        });
        setSession(result);
      } catch (error) {
        toast(error.message, true);
      } finally { btn.disabled = false; }
    };
  });
}

""" + content[end:]
    (public / filename).write_text(content, encoding="utf-8")

class DemoHandler(app.APIHandler):
    def end_headers(self):
        if getattr(self, "new_key", None):
            self.send_header("Set-Cookie", f"{cookie_name}={self.new_key}; Path=/; Secure; HttpOnly; SameSite=Lax")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def dispatch(self, handler):
        self.new_key = None
        path = urlparse(self.path).path
        if path == "/api/health" or path in ("/styles.css", "/app.js"):
            return handler()
        if path == "/api/auth/register":
            self.close_connection = True
            return self._send_json({"error":"Registration disabled for demo"},403)
        jar = SimpleCookie()
        jar.load(self.headers.get("Cookie",""))
        key = jar[cookie_name].value if cookie_name in jar else ""
        with workspace(key) as assigned:
            if assigned != key:
                self.new_key = assigned
            return handler()

    def do_GET(self):
        self.dispatch(super().do_GET)

    def do_POST(self):
        self.dispatch(super().do_POST)

    def do_PATCH(self):
        self.dispatch(super().do_PATCH)

    def _serve_static(self, path):
        if path not in ("/", "/index.html", "/app.js", "/styles.css"):
            return self.send_error(404)
        super()._serve_static(path)

    def _login(self, body):
        role = body.get("role") if isinstance(body, dict) else None
        if not isinstance(role, str) or role not in roles:
            return self._send_json({"error":"Choose a demo role"},400)
        conn = db.get_conn()
        try:
            row = conn.execute("SELECT user_id,name,email,role,assigned_point_id FROM users WHERE email=? AND role=?", (role+"@liiontrack.in",role)).fetchone()
            if not row:
                return self._send_json({"error":"Role unavailable"},404)
            user = dict(row)
            return self._send_json({"token":app.create_token(user),"user":user})
        finally:
            conn.close()

    def _read_json(self):
        if not 0 <= int(self.headers.get("Content-Length",0)) <= 1000000:
            self.close_connection = True
            raise ValueError("Invalid request size")
        return super()._read_json()

with app.ReusableThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT","10000"))), DemoHandler) as server:
    server.serve_forever()
