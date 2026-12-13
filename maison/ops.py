"""A konténerben futó ellenőrző és üzemeltetési parancsok."""
import argparse
import json
import os
import sqlite3
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

from maison import db
from maison.common import admin_token


def request(path, payload=None, headers=None, base="http://localhost:8080"):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(base + path, data=data, headers={"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req, timeout=5) as response:
        return response.status, json.load(response)


def fault(enabled):
    return request("/admin/fault", {"enabled": enabled}, {"Authorization": "Bearer " + admin_token()}, "http://shipping:8081")[1]


def place():
    token = str(uuid.uuid4()) + str(uuid.uuid4())
    headers = {"Idempotency-Key": str(uuid.uuid4()), "Order-Token": token}
    payload = {"customer": "Automatizált demó", "items": [{"sku": "phone-c", "quantity": 1, "price": 1}]}
    status, order = request("/api/orders", payload, headers)
    assert status == 201 and order["total"] == 249900, order
    status, repeated = request("/api/orders", payload, headers)
    assert status == 200 and repeated["id"] == order["id"], repeated
    return order, token


def poll(order_id, token, expected, timeout=25):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        _, order = request("/api/orders/" + order_id, headers={"Authorization": "Bearer " + token})
        if order["status"] == expected:
            return order
        time.sleep(0.3)
    raise AssertionError(f"Elvárt állapot: {expected}; utolsó válasz: {order}")


def smoke():
    start = time.monotonic()
    _, products = request("/api/products")
    assert len(products) == 3
    order, token = place()
    fulfilled = poll(order["id"], token, "fulfilled")
    try:
        request("/api/orders/" + order["id"], headers={"Authorization": "Bearer invalid"})
        raise AssertionError("A hibás rendelési token hozzáférést kapott")
    except urllib.error.HTTPError as error:
        assert error.code == 404
    for bad_token in ("invalid", "tést"):
        try:
            request("/api/admin/orders/" + order["id"] + "/retry", {}, {"Authorization": "Bearer " + bad_token})
            raise AssertionError("A hibás admin token hozzáférést kapott")
        except urllib.error.HTTPError as error:
            assert error.code == 401
    status, receipt = request("/shipments", {"order_id": order["id"]}, {"Authorization": "Bearer " + admin_token()}, "http://shipping:8081")
    assert receipt["shipment"] == fulfilled["shipment"]
    return {"result": "PASS", "flow": "catalog_order_background_fulfillment_idempotency_auth", "order_id": order["id"], "status": fulfilled["status"], "attempts": fulfilled["attempts"], "duration_seconds": round(time.monotonic() - start, 3)}


def recovery():
    started = time.monotonic()
    fault(True)
    try:
        order, token = place()
        failed = poll(order["id"], token, "failed")
        assert failed["attempts"] == 3 and not failed["shipment"]
        fault(False)
        request("/api/admin/orders/" + order["id"] + "/retry", {}, {"Authorization": "Bearer " + admin_token()})
        restored = poll(order["id"], token, "fulfilled")
        assert restored["shipment"]
        return {"result": "PASS", "flow": "shipping_outage_dead_letter_manual_retry", "order_id": order["id"], "failed_attempts": failed["attempts"], "recovered_status": restored["status"], "duration_seconds": round(time.monotonic() - started, 3)}
    finally:
        fault(False)


def backup(target):
    path = Path(target)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise RuntimeError("A célmentés már létezik; válassz új fájlnevet.")
    with db.connect() as source, db.connect(str(path)) as destination:
        source.backup(destination)
        assert destination.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        count = destination.execute("SELECT count(*) FROM orders").fetchone()[0]
    return {"result": "PASS", "backup_orders": count, "integrity": "ok"}


def restore(source):
    target = Path(os.environ.get("DB_PATH", "/data/orders.db"))
    # Csak új, üres volume-on engedélyezett, élő adat nem írható felül.
    if target.exists():
        raise RuntimeError("A céladatbázis létezik; a visszaállításhoz új volume szükséges.")
    target.parent.mkdir(parents=True, exist_ok=True)
    # A mentés lezárt pillanatfelvétel; immutable módban a read-only mounton
    # nem próbál WAL/SHM oldalfájlt létrehozni a SQLite.
    with sqlite3.connect(f"file:{source}?mode=ro&immutable=1", uri=True, factory=db.Connection) as original, db.connect(str(target)) as destination:
        if original.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise RuntimeError("Sérült mentés")
        original.backup(destination)
        count = destination.execute("SELECT count(*) FROM orders").fetchone()[0]
    return {"result": "PASS", "restored_orders": count}


def snapshot():
    with db.connect() as conn:
        return {"orders": [dict(x) for x in conn.execute("SELECT id,status,total FROM orders ORDER BY id")], "stocks": [dict(x) for x in conn.execute("SELECT sku,stock FROM products ORDER BY sku")], "integrity": conn.execute("PRAGMA integrity_check").fetchone()[0]}


def crash_window():
    from maison.worker import deliver
    order, token = place()
    job = db.claim(lease_seconds=1)
    assert job and job["order_id"] == order["id"]
    shipment = deliver(job)
    # A worker itt az elfogadott külső művelet után, a helyi ACK előtt áll le.
    Path("/tmp/crash-window.json").write_text(json.dumps({"id": order["id"], "token": token, "shipment": shipment}))
    return {"order_id": order["id"], "remote_accepted_local_ack": False}


def verify_crash_window():
    window = json.loads(Path("/tmp/crash-window.json").read_text())
    order = poll(window["id"], window["token"], "fulfilled")
    assert order["shipment"] == window["shipment"] and order["attempts"] == 2
    return {"result": "PASS", "order_id": order["id"], "attempts": order["attempts"], "same_remote_receipt": True}


def system_recovery_window():
    """Worker must be stopped. Return synthetic access tokens to the verifier only."""
    from maison.worker import deliver
    accepted, token = place()
    job = db.claim(lease_seconds=1)
    assert job and job["order_id"] == accepted["id"]
    shipment = deliver(job)
    queued, queued_token = place()
    return {"accepted_without_ack": {"id": accepted["id"], "token": token, "shipment": shipment},
            "queued": {"id": queued["id"], "token": queued_token}}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["smoke", "recovery", "fault-on", "fault-off", "backup", "restore", "snapshot", "retry", "crash-window", "verify-crash-window", "system-recovery-window"])
    parser.add_argument("argument", nargs="?")
    args = parser.parse_args()
    if args.command in ("smoke", "recovery", "snapshot", "crash-window", "verify-crash-window", "system-recovery-window"):
        result = {"smoke": smoke, "recovery": recovery, "snapshot": snapshot, "crash-window": crash_window, "verify-crash-window": verify_crash_window, "system-recovery-window": system_recovery_window}[args.command]()
    elif args.command.startswith("fault-"):
        result = fault(args.command == "fault-on")
    elif args.command == "retry":
        result = request("/api/admin/orders/" + args.argument + "/retry", {}, {"Authorization": "Bearer " + admin_token()})[1]
    else:
        if not args.argument:
            parser.error("Fájlútvonal szükséges")
        result = (backup if args.command == "backup" else restore)(args.argument)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
