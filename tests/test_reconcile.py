import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.reconcile import command, environment_lock


class ReconcileLockTests(unittest.TestCase):
    def test_competing_process_is_excluded_and_killed_owner_releases_lock(self):
        with tempfile.TemporaryDirectory() as folder:
            code = "from scripts.reconcile import environment_lock; import sys;\nwith environment_lock(sys.argv[1], 'staging'):\n print('locked', flush=True); sys.stdin.readline()"
            holder = subprocess.Popen([sys.executable, "-c", code, folder], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            try:
                self.assertEqual(holder.stdout.readline().strip(), "locked")
                with self.assertRaisesRegex(RuntimeError, "már fut"):
                    with environment_lock(folder, "staging"):
                        self.fail("Concurrent controller obtained the lock")
                holder.kill()
                holder.wait(timeout=10)
                self.assertTrue((Path(folder) / "staging.lock").is_file())
                # Reuse the same pathname after an uncatchable process termination.
                with environment_lock(folder, "staging"):
                    pass
            finally:
                if holder.poll() is None:
                    holder.kill()
                    holder.wait(timeout=10)
                holder.stdin.close()
                holder.stdout.close()
                holder.stderr.close()

    def test_exception_releases_ownership_without_unlink_race(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                with environment_lock(folder, "dev"):
                    raise ValueError("simulated failure")
            with environment_lock(folder, "dev"):
                self.assertTrue((Path(folder) / "dev.lock").is_file())

    def test_legacy_directory_requires_explicit_safe_migration(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "dev.lock").mkdir()
            with self.assertRaisesRegex(RuntimeError, "Régi könyvtárzár"):
                with environment_lock(folder, "dev"):
                    pass

    def test_subprocess_timeout_is_bounded_and_reported(self):
        with self.assertRaisesRegex(RuntimeError, "időkorlát"):
            command([sys.executable, "-c", "import time; time.sleep(30)"], timeout=0.1)
