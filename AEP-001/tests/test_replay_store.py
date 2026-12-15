import sys
import tempfile
import unittest
from pathlib import Path

AEP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AEP))
from replay_store import ReplayDetected, consume_context


class ReplayStoreTests(unittest.TestCase):
    def test_context_cannot_be_consumed_twice_after_reopen(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "replay.sqlite3")
            consume_context("ctx-001", "key-001", "c2lnbmF0dXJl", db)
            with self.assertRaises(ReplayDetected):
                consume_context("ctx-001", "key-001", "c2lnbmF0dXJl", db)

    def test_distinct_context_ids_are_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "replay.sqlite3")
            consume_context("ctx-001", "key-001", "sig-1", db)
            consume_context("ctx-002", "key-001", "sig-2", db)

    def test_in_memory_database_is_rejected(self):
        with self.assertRaises(ValueError):
            consume_context("ctx-001", "key-001", "sig", ":memory:")


if __name__ == "__main__":
    unittest.main()
