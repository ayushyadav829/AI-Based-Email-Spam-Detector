"""Spam Checker server: web UI + API for the website and the Chrome extension.
Local (default):  python api_server.py            -> http://127.0.0.1:8000
Public hosting:   PUBLIC_MODE=1 HOST=0.0.0.0 python api_server.py   (put HTTPS in front, see admin/ADMIN_README.md)
Privacy: email text is scored in memory and never logged or stored. Passwords / Google tokens are never kept."""
import csv, io, json, os, threading, time, zipfile
from collections import defaultdict, deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import joblib
from preprocess import clean_text
from trusted import is_trusted

BASE = os.path.dirname(os.path.abspath(__file__))
HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", 8000))
PUBLIC = os.environ.get("PUBLIC_MODE") == "1"
RATE = int(os.environ.get("RATE_LIMIT", 60 if PUBLIC else 1000))     # requests per minute per IP
ORIGIN = os.environ.get("ALLOWED_ORIGIN", "" if PUBLIC else "*")
FEEDBACK_ON = (not PUBLIC) or os.environ.get("FEEDBACK_ENABLED") == "1"
MAX_BODY = 2_000_000
MODEL_PATH = os.path.join(BASE, "spam_model.joblib")
FEEDBACK_PATH = os.path.join(BASE, "feedback.csv")

_lock, _hits = threading.Lock(), defaultdict(deque)
_state = {"mtime": 0, "bundle": None}


def get_model():
    """Loads the model, and reloads it automatically when retrain.py replaces the file (no restart needed)."""
    m = os.path.getmtime(MODEL_PATH)
    if m != _state["mtime"]:
        with _lock:
            if m != _state["mtime"]:
                _state["bundle"], _state["mtime"] = joblib.load(MODEL_PATH), m
    return _state["bundle"]


def too_many(ip):
    now, q = time.time(), _hits[ip]
    while q and now - q[0] > 60:
        q.popleft()
    q.append(now)
    if len(_hits) > 5000:
        for k in [k for k, v in _hits.items() if not v or now - v[-1] > 60]:
            _hits.pop(k, None)
    return len(q) > RATE


def score(texts):
    cleaned = [clean_text(str(t)[:20000]) for t in texts]
    return [round(p, 4) for p in get_model()["model"].predict_proba(cleaned)[:, 1]] if cleaned else []


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, obj=None):
        body = json.dumps(obj).encode() if obj is not None else b""
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if ORIGIN:
            self.send_header("Access-Control-Allow-Origin", ORIGIN)
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _file(self, data, ctype, name=None):
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        if name:
            self.send_header("Content-Disposition", f'attachment; filename="{name}"')
        self.end_headers()
        self.wfile.write(data)

    def _ip(self):
        return self.headers.get("X-Forwarded-For", self.client_address[0]).split(",")[0].strip()

    def do_OPTIONS(self):
        self._send(204)

    def do_GET(self):
        if too_many(self._ip()):
            return self._send(429, {"error": "too many requests, slow down"})
        if self.path in ("/", "/index.html"):
            self._file(open(os.path.join(BASE, "web", "index.html"), "rb").read(), "text/html; charset=utf-8")
        elif self.path.startswith("/health"):
            self._send(200, {"status": "ok", "model": get_model()["name"], "public": PUBLIC})
        elif self.path.startswith("/report"):
            p = os.path.join(BASE, "model_report.json")
            self._send(200, json.load(open(p)) if os.path.exists(p) else {})
        elif self.path.startswith("/extension.zip"):
            buf, d = io.BytesIO(), os.path.join(BASE, "chrome_extension")
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
                for f in os.listdir(d):
                    z.write(os.path.join(d, f), f"chrome_extension/{f}")
            self._file(buf.getvalue(), "application/zip", "spam_checker_extension.zip")
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        if too_many(self._ip()):
            return self._send(429, {"error": "too many requests, slow down"})
        try:
            size = int(self.headers.get("Content-Length", 0))
            if size > MAX_BODY:
                return self._send(413, {"error": "request too large"})
            d = json.loads(self.rfile.read(size) or b"{}")
            if self.path.startswith("/predict"):
                texts = d.get("texts", [])[:200]
                out = {"probs": score(texts)}
                if d.get("froms"):
                    out["trusted"] = [is_trusted(f) for f in d["froms"][:200]]
                return self._send(200, out)
            if self.path.startswith("/feedback"):      # user corrections, used later by admin/retrain.py
                if not FEEDBACK_ON:
                    return self._send(403, {"error": "feedback is disabled on this server"})
                label = {"spam": "spam", "ham": "ham"}[d["label"]]
                with _lock, open(FEEDBACK_PATH, "a", newline="", encoding="utf-8") as f:
                    if f.tell() == 0:
                        csv.writer(f).writerow(["text", "label"])
                    csv.writer(f).writerow([str(d["text"])[:5000], label])
                return self._send(200, {"saved": True})
            if self.path.startswith("/mailbox/"):      # password (IMAP) login: local use only
                if PUBLIC:
                    return self._send(403, {"error": "password login is disabled on public servers; use Sign in with Google"})
                import imap_helper
                conn = imap_helper.connect(d["host"], d.get("port", 993), d["user"].strip(), d["password"])
                try:
                    if self.path.endswith("/folders"):
                        return self._send(200, {"folders": imap_helper.list_folders(conn)})
                    mails = imap_helper.fetch_emails(conn, d.get("folder", "INBOX"), min(int(d.get("n", 20)), 50))
                finally:
                    conn.logout()
                probs = score([f"Subject: {m['subject']}\n{m['body']}" for m in mails])
                for m, p in zip(mails, probs):
                    m["p"], m["trusted"] = p, is_trusted(m["from"])
                    del m["body"]
                return self._send(200, {"mails": mails})
            self._send(404, {"error": "not found"})
        except Exception as e:
            self._send(400, {"error": str(e)[:200]})

    def log_message(self, *args):
        pass       # never log requests: they could contain email text


if __name__ == "__main__":
    get_model()
    print(f"Spam Checker running at http://{HOST}:{PORT}  (public mode: {PUBLIC})")
    print("Keep this window open. Press Ctrl+C to stop.")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
