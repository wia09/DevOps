"""Külső szállító helyi, tartós és idempotens szimulátora."""
import json
import os
import secrets
import sqlite3
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from maison.common import admin_token, log
from maison.db import Connection


def connect():
    return sqlite3.connect(os.environ.get("SHIPPING_DB", "/shipping/shipments.db"), timeout=10, factory=Connection)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def reply(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path != "/healthz":
            return self.reply(404, {})
        with connect() as db:
            db.execute("SELECT 1").fetchone()
        self.reply(200, {"status": "ok"})

    def do_POST(self):
        if not secrets.compare_digest(self.headers.get("Authorization", ""), "Bearer " + admin_token()):
            return self.reply(401, {"error": "unauthorized"})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 4096:
                return self.reply(413, {})
            payload = json.loads(self.rfile.read(size))
            if not isinstance(payload, dict):
                raise ValueError()
            with connect() as db:
                if self.path == "/admin/fault" and type(payload.get("enabled")) is bool:
                    db.execute("UPDATE control SET fault=?", (int(payload["enabled"]),))
                    return self.reply(200, {"enabled": payload["enabled"]})
                if self.path != "/shipments":
                    return self.reply(404, {})
                order_id = str(uuid.UUID(payload["order_id"]))
                # Már elfogadott kérés hibamódban is ugyanazt a nyugtát adja.
                old = db.execute("SELECT id FROM shipments WHERE order_id=?", (order_id,)).fetchone()
                if old:
                    return self.reply(200, {"shipment": old[0]})
                if db.execute("SELECT fault FROM control").fetchone()[0]:
                    return self.reply(503, {"error": "simulated_outage"})
                shipment = "SHIP-" + str(uuid.uuid4())
                db.execute("INSERT OR IGNORE INTO shipments VALUES (?,?)", (order_id, shipment))
                shipment = db.execute("SELECT id FROM shipments WHERE order_id=?", (order_id,)).fetchone()[0]
            log("shipment_created", order_id=order_id)
            self.reply(201, {"shipment": shipment})
        except (ValueError, KeyError, TypeError):
            self.reply(400, {"error": "invalid_request"})


def main():
    admin_token()
    Path(os.environ.get("SHIPPING_DB", "/shipping/shipments.db")).parent.mkdir(parents=True, exist_ok=True)
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS shipments(order_id TEXT PRIMARY KEY,id TEXT UNIQUE NOT NULL);
        CREATE TABLE IF NOT EXISTS control(fault INTEGER NOT NULL);
        INSERT INTO control SELECT 0 WHERE NOT EXISTS(SELECT 1 FROM control);
        """)
    log("shipping_started")
    ThreadingHTTPServer(("0.0.0.0", 8081), Handler).serve_forever()


if __name__ == "__main__":
    main()
