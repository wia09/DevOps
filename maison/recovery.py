"""Quiesced two-database backup/restore. Never include secret files in a bundle."""
import argparse
import base64
import hashlib
import io
import json
import os
import sqlite3
import tarfile
import tempfile
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

MAX_ARCHIVE = 8 * 1024 * 1024
MAX_UNPACKED = 12 * 1024 * 1024
NAMES = {"orders.db", "shipping.db", "manifest.json"}


def readonly(path, immutable=False):
    uri = Path(path).resolve().as_uri() + "?mode=ro" + ("&immutable=1" if immutable else "")
    return sqlite3.connect(uri, uri=True)


def inspect(orders_path, shipping_path, immutable=False):
    with closing(readonly(orders_path, immutable)) as orders, closing(readonly(shipping_path, immutable)) as shipping:
        if orders.execute("PRAGMA integrity_check").fetchone()[0] != "ok" or shipping.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise RuntimeError("Sérült rendszeradatbázis")
        return {
            "orders": [dict(zip(("id", "status", "total"), row)) for row in orders.execute("SELECT id,status,total FROM orders ORDER BY id")],
            "stocks": [dict(zip(("sku", "stock"), row)) for row in orders.execute("SELECT sku,stock FROM products ORDER BY sku")],
            "jobs": [dict(zip(("order_id", "state", "attempts", "shipment"), row)) for row in orders.execute("SELECT order_id,state,attempts,shipment FROM jobs ORDER BY order_id")],
            "shipments": [dict(zip(("order_id", "id"), row)) for row in shipping.execute("SELECT order_id,id FROM shipments ORDER BY order_id")],
            "shipping_fault": shipping.execute("SELECT fault FROM control").fetchone()[0],
            "integrity": "ok",
        }


def backup_database(source, target):
    with closing(readonly(source)) as incoming, closing(sqlite3.connect(target)) as outgoing:
        incoming.backup(outgoing)
        if outgoing.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise RuntimeError("Sérült adatbázis-mentés")


def create_bundle(orders_path, shipping_path):
    # Caller must stop API, worker AND shipping. Two independent online backups
    # of actively changing databases are not a consistent system recovery point.
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        for name, source in (("orders.db", orders_path), ("shipping.db", shipping_path)):
            backup_database(source, folder / name)
        snapshot = inspect(folder / "orders.db", folder / "shipping.db", immutable=True)
        manifest = {"format": 1, "created_utc": datetime.now(timezone.utc).isoformat(),
                    "consistency": "all application writers stopped", "snapshot": snapshot,
                    "files": {name: hashlib.sha256((folder / name).read_bytes()).hexdigest() for name in ("orders.db", "shipping.db")}}
        data = {name: (folder / name).read_bytes() for name in ("orders.db", "shipping.db")}
        data["manifest.json"] = json.dumps(manifest, ensure_ascii=False, sort_keys=True).encode()
        output = io.BytesIO()
        with tarfile.open(fileobj=output, mode="w:gz") as archive:
            for name, body in data.items():
                info = tarfile.TarInfo(name)
                info.size, info.mode = len(body), 0o600
                archive.addfile(info, io.BytesIO(body))
        return output.getvalue(), manifest


def restore_bundle(body, orders_path, shipping_path):
    targets = [Path(orders_path), Path(shipping_path)]
    if targets[0].resolve() == targets[1].resolve():
        raise RuntimeError("Két külön céladatbázis szükséges")
    if any(path.exists() for path in targets):
        raise RuntimeError("A visszaállítás csak két új, üres adat-volume-ra engedélyezett")
    if len(body) > MAX_ARCHIVE:
        raise RuntimeError("Túl nagy mentéscsomag")
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        with tarfile.open(fileobj=io.BytesIO(body), mode="r:gz") as archive:
            members = archive.getmembers()
            if len(members) != 3 or {m.name for m in members} != NAMES or any(not m.isfile() for m in members):
                raise RuntimeError("Érvénytelen mentéscsomag-tartalom")
            if sum(m.size for m in members) > MAX_UNPACKED:
                raise RuntimeError("Túl nagy kibontott mentés")
            for member in members:
                (folder / member.name).write_bytes(archive.extractfile(member).read())
        manifest = json.loads((folder / "manifest.json").read_bytes())
        if manifest.get("format") != 1:
            raise RuntimeError("Ismeretlen mentésformátum")
        for name in ("orders.db", "shipping.db"):
            if hashlib.sha256((folder / name).read_bytes()).hexdigest() != manifest["files"].get(name):
                raise RuntimeError("A mentés ellenőrzőösszege hibás")
        if inspect(folder / "orders.db", folder / "shipping.db", immutable=True) != manifest["snapshot"]:
            raise RuntimeError("A mentés tartalma eltér a manifeszttől")
        created = []
        try:
            for name, target in zip(("orders.db", "shipping.db"), targets):
                target.parent.mkdir(parents=True, exist_ok=True)
                # Exclusive creation: never overwrite an existing DB, even on a race.
                with target.open("xb"):
                    pass
                created.append(target)
                with closing(readonly(folder / name, immutable=True)) as source, closing(sqlite3.connect(target)) as dest:
                    source.backup(dest)
            if inspect(*targets) != manifest["snapshot"]:
                raise RuntimeError("A visszatöltött állapot eltér a mentéstől")
        except BaseException:
            # Only files exclusively created by this invocation may be removed.
            for target in created:
                for path in (target, Path(str(target) + "-wal"), Path(str(target) + "-shm"), Path(str(target) + "-journal")):
                    path.unlink(missing_ok=True)
            raise
        return {"result": "PASS", "snapshot_equal": True, "manifest": manifest}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["create", "restore", "inspect"])
    parser.add_argument("archive", nargs="?")
    parser.add_argument("--quiesced", action="store_true", help="Minden adatíró szolgáltatás leállítva")
    args = parser.parse_args()
    orders = os.environ.get("DB_PATH", "/data/orders.db")
    shipping = os.environ.get("SHIPPING_DB", "/shipping/shipments.db")
    if args.command == "create":
        if not args.quiesced:
            parser.error("A create művelethez --quiesced és minden adatíró leállítása szükséges")
        body, manifest = create_bundle(orders, shipping)
        # Internal transport to the host verifier; never store this JSON as evidence.
        result = {"manifest": manifest, "archive_base64": base64.b64encode(body).decode()}
    elif args.command == "restore":
        if not args.archive:
            parser.error("Mentéscsomag szükséges")
        result = restore_bundle(Path(args.archive).read_bytes(), orders, shipping)
    else:
        result = inspect(orders, shipping)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
