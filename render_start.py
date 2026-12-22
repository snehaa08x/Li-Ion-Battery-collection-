"""Render entry point for a temporary, password-protected class demo."""
import os
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root / "backend"))
password = os.environ.get("DEMO_PASSWORD", "")
if len(password) < 12 or not os.environ.get("LIION_SECRET_KEY"):
    raise SystemExit("Set DEMO_PASSWORD (12+ characters) and LIION_SECRET_KEY.")
import app
import db

class DemoHandler(app.APIHandler):
    def _serve_static(self, path):
        if path not in ("/", "/index.html", "/styles.css", "/app.js"):
            return self.send_error(404)
        super()._serve_static(path)

    def do_POST(self):
        if urlsplit(self.path).path == "/api/auth/register":
            self.close_connection = True
            return self._send_json({"error": "Registration disabled for demo"}, 403)
        super().do_POST()

    def _read_json(self):
        if int(self.headers.get("Content-Length", 0)) > 1000000:
            self.close_connection = True
            raise ValueError("Request too large")
        return super()._read_json()

with tempfile.TemporaryDirectory() as folder:
    db.DB_PATH = str(Path(folder) / "demo.db")
    db.init_db()
    conn = db.get_conn()
    with conn:
        for row in conn.execute("SELECT user_id FROM users").fetchall():
            conn.execute("UPDATE users SET password_hash=? WHERE user_id=?",
                         (db.hash_password(password), row[0]))
    conn.close()
    app.FRONTEND_DIR = folder
    for file in ("index.html", "styles.css", "app.js"):
        content = (root / "frontend" / file).read_text(encoding="utf-8")
        if file == "index.html":
            content = content.replace("</head>", '<style>.demo-box,#toggleAuthMode{display:none!important}</style></head>')
            content = content.replace('<form id="loginForm"', '<p>Temporary class demo. Use sample data only.</p><form id="loginForm"')
        (Path(folder) / file).write_text(content, encoding="utf-8")
    with app.ReusableThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "10000"))), DemoHandler) as server:
        server.serve_forever()
