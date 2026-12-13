import io
import json
import sqlite3
import tarfile
import tempfile
import unittest
from pathlib import Path

from maison import db
from maison.recovery import create_bundle, inspect, restore_bundle


class SystemRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.orders, self.shipping = self.root / "orders.db", self.root / "shipping.db"
        db.initialize(self.orders)
        with sqlite3.connect(self.shipping, factory=db.Connection) as conn:
            conn.executescript("CREATE TABLE shipments(order_id TEXT PRIMARY KEY,id TEXT UNIQUE NOT NULL); CREATE TABLE control(fault INTEGER); INSERT INTO control VALUES(0);")
        self.order, _ = db.create_order({"customer": "Recovery test", "items": [{"sku": "phone-a", "quantity": 1}]}, "recovery-key-001", "test-order-token-" * 4, self.orders)
        db.claim(self.orders, lease_seconds=-1)
        with sqlite3.connect(self.shipping, factory=db.Connection) as conn:
            conn.execute("INSERT INTO shipments VALUES (?,?)", (self.order["id"], "SHIP-already-accepted"))

    def tearDown(self):
        self.tmp.cleanup()

    def test_both_databases_processing_job_and_existing_receipt_are_restored(self):
        body, manifest = create_bundle(self.orders, self.shipping)
        target = self.root / "restored"
        result = restore_bundle(body, target / "orders.db", target / "shipping.db")
        self.assertTrue(result["snapshot_equal"])
        self.assertEqual(inspect(target / "orders.db", target / "shipping.db"), manifest["snapshot"])
        self.assertEqual(manifest["snapshot"]["jobs"][0]["state"], "processing")
        self.assertEqual(manifest["snapshot"]["shipments"][0]["id"], "SHIP-already-accepted")
        with self.assertRaises(RuntimeError):
            restore_bundle(body, target / "orders.db", target / "shipping.db")

    def test_corrupt_database_is_rejected_before_target_creation(self):
        body, _ = create_bundle(self.orders, self.shipping)
        output = io.BytesIO()
        with tarfile.open(fileobj=io.BytesIO(body), mode="r:gz") as source, tarfile.open(fileobj=output, mode="w:gz") as dest:
            for member in source.getmembers():
                data = source.extractfile(member).read()
                if member.name == "orders.db":
                    data = data[:-1] + bytes([data[-1] ^ 1])
                member.size = len(data)
                dest.addfile(member, io.BytesIO(data))
        orders, shipping = self.root / "new-orders.db", self.root / "new-shipping.db"
        with self.assertRaisesRegex(RuntimeError, "ellenőrzőösszege"):
            restore_bundle(output.getvalue(), orders, shipping)
        self.assertFalse(orders.exists())
        self.assertFalse(shipping.exists())

    def test_archive_path_traversal_is_rejected(self):
        output = io.BytesIO()
        with tarfile.open(fileobj=output, mode="w:gz") as archive:
            info = tarfile.TarInfo("../escape.db")
            info.size = 1
            archive.addfile(info, io.BytesIO(b"x"))
        with self.assertRaisesRegex(RuntimeError, "tartalom"):
            restore_bundle(output.getvalue(), self.root / "a.db", self.root / "b.db")
