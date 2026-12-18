"""Basic storage regression tests that run without external services."""
import os
import tempfile
import unittest

_TEST_DB = os.path.join(
    tempfile.gettempdir(), "qureo_meta_database_test_" + str(os.getpid()) + ".sqlite3"
)
os.environ["BOT_DB_PATH"] = _TEST_DB
os.environ.pop("DATABASE_URL", None)

import database


class DatabaseTests(unittest.TestCase):
    @classmethod
    def tearDownClass(cls):
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(_TEST_DB + suffix)
            except FileNotFoundError:
                pass

    def test_schema_and_support_category(self):
        with database.db_connect() as connection:
            names = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
            for name in database.TABLES:
                self.assertIn(name, names)
            columns = {
                row[1]
                for row in connection.execute(
                    'PRAGMA table_info("support_tickets")'
                ).fetchall()
            }
            self.assertIn("category", columns)

    def test_insert_returning_and_commit(self):
        with database.db_connect() as connection:
            cursor = connection.execute(
                "INSERT INTO user_feedback(user_id,message,created_at,status) "
                "VALUES(?,?,?,'new') RETURNING id",
                (123456, "storage smoke test", "2026-12-18T00:00:00+00:00"),
            )
            inserted_id = cursor.fetchone()[0]
            self.assertIsInstance(inserted_id, int)
            self.assertGreater(inserted_id, 0)

        with database.db_connect() as connection:
            row = connection.execute(
                "SELECT message FROM user_feedback WHERE id=?",
                (inserted_id,),
            ).fetchone()
            self.assertEqual(row[0], "storage smoke test")

    def test_vip_membership_persists_and_is_unique(self):
        with database.db_connect() as connection:
            statement = (
                "INSERT INTO vip_members(user_id,granted_by,granted_at) "
                "VALUES(?,?,?) ON CONFLICT(user_id) DO NOTHING"
            )
            first = connection.execute(
                statement, (777001, 123, "2026-12-18T00:00:00+00:00")
            )
            second = connection.execute(
                statement, (777001, 123, "2026-12-18T00:00:00+00:00")
            )
            count = connection.execute(
                "SELECT COUNT(*) FROM vip_members WHERE user_id=?", (777001,)
            ).fetchone()[0]
            self.assertEqual(first.rowcount, 1)
            self.assertEqual(second.rowcount, 0)
            self.assertEqual(count, 1)

    def test_conflict_do_nothing_is_supported(self):
        with database.db_connect() as connection:
            statement = (
                "INSERT INTO ai_employees(employee_key,enabled,updated_at) "
                "VALUES(?,1,?) ON CONFLICT(employee_key) DO NOTHING"
            )
            connection.execute(statement, ("test-agent", "2026-12-18T00:00:00+00:00"))
            connection.execute(statement, ("test-agent", "2026-12-18T00:00:00+00:00"))
            count = connection.execute(
                "SELECT COUNT(*) FROM ai_employees WHERE employee_key=?",
                ("test-agent",),
            ).fetchone()[0]
            self.assertEqual(count, 1)


if __name__ == "__main__":
    unittest.main()
