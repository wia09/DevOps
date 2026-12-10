import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from maison.common import admin_token, authorized


class SecretTests(unittest.TestCase):
    def setUp(self):
        admin_token.cache_clear()

    def tearDown(self):
        admin_token.cache_clear()

    def test_validated_secret_survives_temporary_host_share_loss(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "admin_token"
            token = "test-only-local-secret-" * 3
            path.write_text(token, encoding="utf-8")
            with patch.dict(os.environ, ADMIN_TOKEN_FILE=str(path)):
                self.assertEqual(admin_token(), token)
                path.unlink()
                self.assertTrue(authorized("Bearer " + token))
                self.assertFalse(authorized("Bearer téves"))
                admin_token.cache_clear()
                with self.assertRaises(FileNotFoundError):
                    admin_token()

    def test_invalid_startup_secret_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "admin_token"
            path.write_text("short", encoding="utf-8")
            with patch.dict(os.environ, ADMIN_TOKEN_FILE=str(path)):
                with self.assertRaises(RuntimeError):
                    admin_token()


if __name__ == "__main__":
    unittest.main()
