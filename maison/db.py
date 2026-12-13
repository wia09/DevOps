"""Tranzakciók, készletfoglalás és tartós outbox."""
import hashlib
import json
import os
import secrets
import sqlite3
import time
import uuid
from contextlib import contextmanager
from pathlib import Path


class Connection(sqlite3.Connection):
    def __exit__(self, *args):
        try:
            return super().__exit__(*args)
        finally:
            self.close()


def connect(path=None):
    db = sqlite3.connect(path or os.environ.get("DB_PATH", "/data/orders.db"), timeout=10, factory=Connection)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA busy_timeout=10000")
    return db


@contextmanager
def transaction(path=None):
    db = connect(path)
    try:
        db.execute("BEGIN IMMEDIATE")
        yield db
        db.commit()
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()


def initialize(path=None):
    target = path or os.environ.get("DB_PATH", "/data/orders.db")
    Path(target).parent.mkdir(parents=True, exist_ok=True)
    db = connect(target)
    try:
        db.execute("PRAGMA journal_mode=WAL")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version > 1:
            raise RuntimeError("Az adatbázis újabb sémát használ; a visszaállítás nem biztonságos.")
        db.executescript("""
        CREATE TABLE IF NOT EXISTS products (
          sku TEXT PRIMARY KEY, name TEXT NOT NULL, price INTEGER NOT NULL CHECK(price>0),
          stock INTEGER NOT NULL CHECK(stock>=0));
        CREATE TABLE IF NOT EXISTS orders (
          id TEXT PRIMARY KEY, customer TEXT NOT NULL, status TEXT NOT NULL,
          total INTEGER NOT NULL, created REAL NOT NULL, updated REAL NOT NULL,
          idem TEXT UNIQUE NOT NULL, fingerprint TEXT NOT NULL, token_hash TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS items (
          order_id TEXT NOT NULL REFERENCES orders(id), sku TEXT NOT NULL REFERENCES products(sku),
          quantity INTEGER NOT NULL CHECK(quantity>0), price INTEGER NOT NULL,
          PRIMARY KEY(order_id,sku));
        CREATE TABLE IF NOT EXISTS jobs (
          order_id TEXT PRIMARY KEY REFERENCES orders(id), state TEXT NOT NULL,
          attempts INTEGER NOT NULL DEFAULT 0, available REAL NOT NULL,
          lease_until REAL NOT NULL DEFAULT 0, lease_token TEXT, error TEXT, shipment TEXT);
        CREATE INDEX IF NOT EXISTS jobs_pending ON jobs(state,available,lease_until);
        CREATE TABLE IF NOT EXISTS heartbeat (id INTEGER PRIMARY KEY CHECK(id=1), updated REAL NOT NULL);
        INSERT OR IGNORE INTO products VALUES ('phone-a','Aurora 128 GB',129900,20);
        INSERT OR IGNORE INTO products VALUES ('phone-b','Nova 256 GB',189900,15);
        INSERT OR IGNORE INTO products VALUES ('phone-c','Orbit 512 GB',249900,10);
        PRAGMA user_version=1;
        """)
        db.commit()
    finally:
        db.close()


class DomainError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def validate(payload):
    if not isinstance(payload, dict):
        raise DomainError("JSON objektum szükséges.")
    customer = payload.get("customer")
    lines = payload.get("items")
    if not isinstance(customer, str) or not 2 <= len(customer.strip()) <= 80:
        raise DomainError("A vásárlói jelölés 2–80 karakter legyen, személyes adat nélkül.")
    if not isinstance(lines, list) or not 1 <= len(lines) <= 10:
        raise DomainError("1–10 különböző tétel szükséges.")
    result = []
    for line in lines:
        if not isinstance(line, dict):
            raise DomainError("Érvénytelen tétel.")
        sku, quantity = line.get("sku"), line.get("quantity")
        if not isinstance(sku, str) or type(quantity) is not int or not 1 <= quantity <= 10:
            raise DomainError("A mennyiség 1–10 közötti egész szám legyen.")
        result.append({"sku": sku, "quantity": quantity})
    if len({x["sku"] for x in result}) != len(result):
        raise DomainError("Egy termék csak egyszer szerepelhet.")
    return {"customer": customer.strip(), "items": sorted(result, key=lambda x: x["sku"])}


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def create_order(payload, idem, access_token, path=None):
    normalized = validate(payload)
    if not isinstance(idem, str) or not 8 <= len(idem) <= 128:
        raise DomainError("8–128 karakteres Idempotency-Key fejléc szükséges.")
    if not access_token or not 32 <= len(access_token) <= 128:
        raise DomainError("32–128 karakteres Order-Token fejléc szükséges.")
    fingerprint = digest(json.dumps(normalized, sort_keys=True))
    now = time.time()
    with transaction(path) as db:
        old = db.execute("SELECT * FROM orders WHERE idem=?", (idem,)).fetchone()
        if old:
            if old["fingerprint"] != fingerprint or not secrets.compare_digest(old["token_hash"], digest(access_token)):
                raise DomainError("Az idempotenciakulcs már más kéréshez tartozik.", 409)
            return {"id": old["id"], "status": old["status"], "total": old["total"]}, False
        lines, total = [], 0
        for item in normalized["items"]:
            product = db.execute("SELECT * FROM products WHERE sku=?", (item["sku"],)).fetchone()
            if not product:
                raise DomainError("Ismeretlen termék.", 404)
            updated = db.execute("UPDATE products SET stock=stock-? WHERE sku=? AND stock>=?",
                                 (item["quantity"], item["sku"], item["quantity"]))
            if updated.rowcount != 1:
                raise DomainError("Nincs elegendő készlet; a rendelés nem került mentésre.", 409)
            lines.append((item["sku"], item["quantity"], product["price"]))
            total += product["price"] * item["quantity"]
        order_id = str(uuid.uuid4())
        db.execute("INSERT INTO orders VALUES (?,?,?,?,?,?,?,?,?)",
                   (order_id, normalized["customer"], "queued", total, now, now, idem, fingerprint, digest(access_token)))
        db.executemany("INSERT INTO items VALUES (?,?,?,?)", [(order_id, *line) for line in lines])
        db.execute("INSERT INTO jobs(order_id,state,available) VALUES (?,'pending',?)", (order_id, now))
    return {"id": order_id, "status": "queued", "total": total}, True


def get_order(order_id, token, path=None):
    with connect(path) as db:
        order = db.execute("SELECT * FROM orders WHERE id=?", (order_id,)).fetchone()
        if not order or not secrets.compare_digest(order["token_hash"], digest(token)):
            raise DomainError("A rendelés nem található vagy a hozzáférés nem megfelelő.", 404)
        job = db.execute("SELECT attempts,error,shipment FROM jobs WHERE order_id=?", (order_id,)).fetchone()
        items = [dict(x) for x in db.execute("SELECT sku,quantity,price FROM items WHERE order_id=?", (order_id,))]
        return {k: order[k] for k in ("id", "status", "total", "created", "updated")} | dict(job) | {"items": items}


def receipt(order_id, token, path=None):
    order = get_order(order_id, token, path)
    if order["status"] != "fulfilled":
        raise DomainError("Feladási bizonylat csak teljesült rendeléshez tölthető le.", 409)
    return {"receipt_version": 1, "kind": "demo_shipping_confirmation", "order_id": order["id"],
            "issued_at": order["updated"], "currency": "HUF", "total": order["total"],
            "items": order["items"], "shipment": order["shipment"]}


def retry(order_id, path=None):
    with transaction(path) as db:
        changed = db.execute("UPDATE jobs SET state='pending',attempts=0,available=?,error=NULL WHERE order_id=? AND state='dead'",
                             (time.time(), order_id)).rowcount
        if not changed:
            raise DomainError("Csak sikertelen, lezárt feldolgozás indítható újra.", 409)
        db.execute("UPDATE orders SET status='queued',updated=? WHERE id=?", (time.time(), order_id))


def claim(path=None, lease_seconds=10):
    now = time.time()
    with transaction(path) as db:
        db.execute("INSERT INTO heartbeat VALUES(1,?) ON CONFLICT(id) DO UPDATE SET updated=excluded.updated", (now,))
        row = db.execute("SELECT * FROM jobs WHERE (state='pending' AND available<=?) OR (state='processing' AND lease_until<?) ORDER BY available LIMIT 1", (now, now)).fetchone()
        if not row:
            return None
        token = secrets.token_hex(16)
        db.execute("UPDATE jobs SET state='processing',attempts=attempts+1,lease_until=?,lease_token=? WHERE order_id=?",
                   (now + lease_seconds, token, row["order_id"]))
        return dict(row) | {"attempts": row["attempts"] + 1, "lease_token": token}


def finish(job, shipment=None, error=None, path=None, max_attempts=3, retry_base=2):
    now = time.time()
    with transaction(path) as db:
        current = db.execute("SELECT lease_token FROM jobs WHERE order_id=? AND state='processing'", (job["order_id"],)).fetchone()
        if not current or current["lease_token"] != job["lease_token"]:
            return False  # Egy lejárt worker nem írhatja felül az új tulajdonost.
        state = "done" if shipment else ("dead" if job["attempts"] >= max_attempts else "pending")
        status = "fulfilled" if shipment else ("failed" if state == "dead" else "retrying")
        db.execute("UPDATE jobs SET state=?,available=?,lease_until=0,lease_token=NULL,error=?,shipment=? WHERE order_id=?",
                   (state, now + retry_base * 2 ** (job["attempts"] - 1), error, shipment, job["order_id"]))
        db.execute("UPDATE orders SET status=?,updated=? WHERE id=?", (status, now, job["order_id"]))
        return True
