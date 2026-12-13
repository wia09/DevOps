import json
import os
import sqlite3
import threading
import time
import uuid
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from maison import db
from maison.common import admin_token, authorized, log

COUNTERS = Counter()
LATENCY = Counter()
LOCK = threading.Lock()
BUCKETS = (0.01, 0.05, 0.1, 0.3, 1, 3, 10)


def metrics():
    with LOCK:
        counts, latency = COUNTERS.copy(), LATENCY.copy()
    lines = ["# TYPE maison_http_requests_total counter"]
    for (route, method, status), count in sorted(counts.items()):
        lines.append(f'maison_http_requests_total{{route="{route}",method="{method}",status="{status}"}} {count}')
    lines.append("# TYPE maison_http_duration_seconds histogram")
    for bound in (*BUCKETS, "+Inf"):
        lines.append(f'maison_http_duration_seconds_bucket{{le="{bound}"}} {latency[bound]}')
    lines += [f'maison_http_duration_seconds_count {latency["count"]}', f'maison_http_duration_seconds_sum {latency["sum"]}']
    with db.connect() as conn:
        for state in ("pending", "processing", "dead", "done"):
            count = conn.execute("SELECT count(*) FROM jobs WHERE state=?", (state,)).fetchone()[0]
            lines.append(f'maison_jobs{{state="{state}"}} {count}')
        heartbeat = conn.execute("SELECT updated FROM heartbeat WHERE id=1").fetchone()
        lines.append(f'maison_worker_heartbeat_age_seconds {time.time() - heartbeat[0] if heartbeat else 999999}')
        row = conn.execute("SELECT min(o.created) FROM orders o JOIN jobs j ON o.id=j.order_id WHERE j.state!='done'").fetchone()
        lines.append(f'maison_oldest_unfinished_seconds {time.time() - row[0] if row[0] else 0}')
        total, good = conn.execute("SELECT count(*),coalesce(sum(CASE WHEN status='fulfilled' AND updated-created<=30 THEN 1 ELSE 0 END),0) FROM orders WHERE created<=? AND created>=?", (time.time()-30, time.time()-30*86400)).fetchone()
        lines += [f"maison_slo_eligible_orders {total}", f"maison_slo_good_orders {good}"]
    return "\n".join(lines) + "\n"


class Handler(BaseHTTPRequestHandler):
    server_version = "MaisonOrders"
    timeout = 5

    def log_message(self, *_):
        pass

    def reply(self, status, payload, content_type="application/json; charset=utf-8"):
        body = payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode()
        self.response_status = status
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Request-ID", self.request_id)
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(body)

    def payload(self):
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 16384:
                raise db.DomainError("A kérés mérete nem megfelelő.", 413)
            if self.headers.get_content_type() != "application/json":
                raise db.DomainError("application/json szükséges.", 415)
            return json.loads(self.rfile.read(size))
        except (ValueError, UnicodeError):
            raise db.DomainError("Érvénytelen JSON.") from None

    def authorize_admin(self):
        if not authorized(self.headers.get("Authorization", "")):
            raise db.DomainError("Adminisztrátori hozzáférés szükséges.", 401)

    def dispatch(self):
        path = urlsplit(self.path).path
        self.route = "unknown"
        if self.command == "GET" and path in ("/", "/app.js", "/style.css"):
            self.route = "static"
            filename, mime = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"), "/style.css": ("style.css", "text/css")}[path]
            return self.reply(200, (Path(__file__).parent / "static" / filename).read_bytes(), mime + "; charset=utf-8")
        if self.command == "GET" and path in ("/healthz", "/readyz"):
            self.route = path
            if path == "/readyz":
                with db.connect() as conn:
                    conn.execute("SELECT count(*) FROM products").fetchone()
            return self.reply(200, {"status": "ok", "version": os.environ.get("APP_VERSION", "dev")})
        if self.command == "GET" and path == "/metrics":
            self.route = path
            return self.reply(200, metrics().encode(), "text/plain; version=0.0.4")
        if self.command == "GET" and path == "/api/products":
            self.route = path
            with db.connect() as conn:
                products = [dict(x) for x in conn.execute("SELECT * FROM products ORDER BY price")]
            return self.reply(200, products)
        if self.command == "POST" and path == "/api/orders":
            self.route = path
            order, created = db.create_order(self.payload(), self.headers.get("Idempotency-Key"), self.headers.get("Order-Token"))
            log("order_accepted", request_id=self.request_id, order_id=order["id"], created=created)
            return self.reply(201 if created else 200, order)
        parts = path.strip("/").split("/")
        if len(parts) == 4 and parts[:2] == ["api", "orders"] and parts[3] == "receipt" and self.command == "GET":
            self.route = "/api/orders/:id/receipt"
            token = self.headers.get("Authorization", "").removeprefix("Bearer ")
            return self.reply(200, db.receipt(parts[2], token))
        if len(parts) == 3 and parts[:2] == ["api", "orders"] and self.command == "GET":
            self.route = "/api/orders/:id"
            token = self.headers.get("Authorization", "").removeprefix("Bearer ")
            return self.reply(200, db.get_order(parts[2], token))
        if len(parts) == 5 and parts[:3] == ["api", "admin", "orders"] and parts[4] == "retry" and self.command == "POST":
            self.route = "/api/admin/orders/:id/retry"
            self.authorize_admin()
            db.retry(parts[3])
            log("admin_retry", order_id=parts[3], request_id=self.request_id)
            return self.reply(202, {"status": "queued"})
        raise db.DomainError("Az útvonal nem található.", 404)

    def handle_request(self):
        started = time.monotonic()
        self.request_id = str(uuid.uuid4())
        self.response_status, self.route = 500, "unknown"
        try:
            self.dispatch()
        except db.DomainError as error:
            self.reply(error.status, {"error": str(error)})
        except sqlite3.Error as error:
            log("api_db_error", request_id=self.request_id, error=type(error).__name__)
            self.reply(503, {"error": "Az adattár átmenetileg nem elérhető."})
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            self.response_status = 499
        finally:
            elapsed = time.monotonic() - started
            if self.route not in ("/metrics", "/healthz", "/readyz", "static"):
                with LOCK:
                    COUNTERS[(self.route, self.command, str(self.response_status))] += 1
                    LATENCY["count"] += 1
                    LATENCY["sum"] += elapsed
                    LATENCY["+Inf"] += 1
                    for bound in BUCKETS:
                        if elapsed <= bound:
                            LATENCY[bound] += 1
                log("http_request", request_id=self.request_id, route=self.route, method=self.command,
                    status=self.response_status, duration_ms=round(elapsed * 1000, 2))

    do_GET = handle_request
    do_POST = handle_request
    do_PUT = handle_request
    do_DELETE = handle_request


def main():
    admin_token()
    db.initialize()
    log("api_started", version=os.environ.get("APP_VERSION", "dev"))
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()


if __name__ == "__main__":
    main()
