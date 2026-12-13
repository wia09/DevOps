import concurrent.futures
import json
import os
import tempfile
import time
import unittest

from maison import db

TOKEN = "unit-test-order-token-" * 3


class DomainTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "test.db")
        db.initialize(self.path)

    def tearDown(self):
        self.tmp.cleanup()

    def create(self, key="test-key-001", items=None, **extra):
        return db.create_order({"customer": "Teszt", "items": items or [{"sku": "phone-a", "quantity": 1}], **extra}, key, TOKEN, self.path)

    def test_server_owns_price_and_outbox_is_atomic(self):
        result, _ = self.create(items=[{"sku": "phone-a", "quantity": 2, "price": 1}])
        self.assertEqual(result["total"], 259800)
        with db.connect(self.path) as conn:
            self.assertEqual(conn.execute("SELECT stock FROM products WHERE sku='phone-a'").fetchone()[0], 18)
            self.assertEqual(conn.execute("SELECT count(*) FROM jobs").fetchone()[0], 1)

    def test_multi_item_failure_rolls_back_stock_and_outbox(self):
        with self.assertRaises(db.DomainError):
            # validate() sorts SKUs: fail after the first real stock update.
            self.create(items=[{"sku": "phone-a", "quantity": 1}, {"sku": "zz-missing", "quantity": 1}])
        with db.connect(self.path) as conn:
            self.assertEqual(conn.execute("SELECT stock FROM products WHERE sku='phone-a'").fetchone()[0], 20)
            self.assertEqual(conn.execute("SELECT count(*) FROM orders").fetchone()[0], 0)
            self.assertEqual(conn.execute("SELECT count(*) FROM jobs").fetchone()[0], 0)
        # A rejected transaction must not consume the idempotency key either.
        corrected, created = self.create()
        self.assertTrue(created)
        self.assertEqual(db.get_order(corrected["id"], TOKEN, self.path)["status"], "queued")

    def test_same_key_does_not_duplicate_or_reserve_twice(self):
        a = self.create()
        b = self.create()
        self.assertEqual(a[0]["id"], b[0]["id"])
        self.assertFalse(b[1])
        with self.assertRaises(db.DomainError):
            self.create(customer="Másik vásárló")
        with db.connect(self.path) as conn:
            self.assertEqual(conn.execute("SELECT stock FROM products WHERE sku='phone-a'").fetchone()[0], 19)

    def test_concurrent_orders_never_oversell(self):
        def place(i):
            try:
                self.create(key=f"parallel-{i:03d}", items=[{"sku": "phone-a", "quantity": 10}])
                return True
            except db.DomainError as error:
                self.assertEqual(error.status, 409)
                return False
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(place, range(8)))
        self.assertEqual(sum(results), 2)
        with db.connect(self.path) as conn:
            self.assertEqual(conn.execute("SELECT stock FROM products WHERE sku='phone-a'").fetchone()[0], 0)

    def test_receipt_requires_fulfillment_and_original_access_token(self):
        order, _ = self.create()
        with self.assertRaises(db.DomainError) as pending:
            db.receipt(order["id"], TOKEN, self.path)
        self.assertEqual(pending.exception.status, 409)
        job = db.claim(self.path)
        db.finish(job, shipment="SHIP-receipt-test", path=self.path)
        with self.assertRaises(db.DomainError) as unauthorized:
            db.receipt(order["id"], "invalid", self.path)
        self.assertEqual(unauthorized.exception.status, 404)
        result = db.receipt(order["id"], TOKEN, self.path)
        self.assertEqual(result["receipt_version"], 1)
        self.assertEqual(result["shipment"], "SHIP-receipt-test")
        self.assertEqual(result["total"], 129900)
        self.assertEqual(sum(i["price"] * i["quantity"] for i in result["items"]), result["total"])

    def test_invalid_quantity_duplicate_and_token(self):
        for value in (True, 0, -1, 1.5, 11, "2"):
            with self.subTest(value=value), self.assertRaises(db.DomainError):
                self.create(items=[{"sku": "phone-a", "quantity": value}])
        with self.assertRaises(db.DomainError):
            self.create(items=[{"sku": "phone-a", "quantity": 1}] * 2)
        result, _ = self.create()
        with self.assertRaises(db.DomainError):
            db.get_order(result["id"], "invalid", self.path)

    def test_retry_exhaustion_and_manual_recovery(self):
        result, _ = self.create()
        for _ in range(3):
            job = db.claim(self.path)
            self.assertIsNotNone(job)
            db.finish(job, error="HTTPError", path=self.path, retry_base=0)
        self.assertEqual(db.get_order(result["id"], TOKEN, self.path)["status"], "failed")
        self.assertIsNone(db.claim(self.path))
        db.retry(result["id"], self.path)
        job = db.claim(self.path)
        db.finish(job, shipment="SHIP-recovered", path=self.path)
        self.assertEqual(db.get_order(result["id"], TOKEN, self.path)["status"], "fulfilled")
        with self.assertRaises(db.DomainError):
            db.retry(result["id"], self.path)

    def test_expired_lease_is_reclaimed_and_stale_ack_rejected(self):
        self.create()
        first = db.claim(self.path, lease_seconds=-1)
        second = db.claim(self.path)
        self.assertEqual(first["order_id"], second["order_id"])
        self.assertNotEqual(first["lease_token"], second["lease_token"])
        self.assertFalse(db.finish(first, shipment="SHIP-stale", path=self.path))
        self.assertTrue(db.finish(second, shipment="SHIP-current", path=self.path))

    def test_sqlite_online_backup_preserves_committed_orders(self):
        result, _ = self.create()
        target = self.path + ".backup"
        with db.connect(self.path) as source, db.connect(target) as backup:
            source.backup(backup)
        self.assertEqual(db.get_order(result["id"], TOKEN, target)["total"], result["total"])
        with db.connect(target) as conn:
            self.assertEqual(conn.execute("PRAGMA integrity_check").fetchone()[0], "ok")

    def test_future_schema_blocks_unsafe_downgrade(self):
        with db.connect(self.path) as conn:
            conn.execute("PRAGMA user_version=999")
        with self.assertRaises(RuntimeError):
            db.initialize(self.path)


if __name__ == "__main__":
    unittest.main()
