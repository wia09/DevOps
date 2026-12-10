import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from maison import db
from maison.ops import backup, restore, snapshot


class RestoreTests(unittest.TestCase):
    def test_backup_to_fresh_database_and_refuse_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            source, saved, target = [str(Path(folder) / name) for name in ("source.db", "backup.db", "restored.db")]
            with patch.dict(os.environ, DB_PATH=source):
                db.initialize()
                db.create_order({"customer": "Mentési teszt", "items": [{"sku": "phone-b", "quantity": 2}]}, "backup-key-001", "test-order-token-" * 4)
                expected = snapshot()
                backup(saved)
                with self.assertRaises(RuntimeError):
                    backup(saved)
            with patch.dict(os.environ, DB_PATH=target):
                restored = restore(saved)
                self.assertEqual(restored["restored_orders"], 1)
                self.assertEqual(snapshot(), expected)
                with self.assertRaises(RuntimeError):
                    restore(saved)


if __name__ == "__main__":
    unittest.main()
