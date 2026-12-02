import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import database
import pet


class TestStudyBuddy(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_db = database.DB_PATH
        database.DB_PATH = Path(self.temp_dir.name) / "pet-test.db"
        database.init_db()
        database.init_pet()

        from app import app
        self.app = app
        self.client = app.test_client()

    def tearDown(self):
        database.DB_PATH = self.original_db
        self.temp_dir.cleanup()

    def test_all_duration_rewards(self):
        expected = {
            15 * 60: 5,
            25 * 60: 10,
            45 * 60: 15,
            60 * 60: 20
        }

        for duration, reward in expected.items():
            self.assertEqual(pet.get_study_reward(duration), reward)

    def test_invalid_duration_is_rejected(self):
        self.assertIsNone(pet.get_study_reward("999"))
        self.assertFalse(pet.start_study_session("999"))

        conn = database.get_connection()
        try:
            count = conn.execute(
                "SELECT COUNT(*) FROM study_sessions"
            ).fetchone()[0]
        finally:
            conn.close()

        self.assertEqual(count, 0)

    def test_active_timer_survives_page_refresh(self):
        self.assertTrue(pet.start_study_session(45 * 60))

        first_page = self.client.get("/pet")
        second_page = self.client.get("/pet")

        self.assertIn(b"45-minute", first_page.data)
        self.assertIn(b"45-minute", second_page.data)

        conn = database.get_connection()
        try:
            session = conn.execute(
                "SELECT duration_seconds, completed FROM study_sessions"
            ).fetchone()
        finally:
            conn.close()

        self.assertEqual(session["duration_seconds"], 45 * 60)
        self.assertEqual(session["completed"], 0)

    def test_early_and_duplicate_completion_are_prevented(self):
        self.assertTrue(pet.start_study_session(15 * 60))

        conn = database.get_connection()
        try:
            conn.execute(
                "UPDATE study_sessions SET started_at = ? WHERE completed = 0",
                (int(time.time()),)
            )
            conn.commit()
        finally:
            conn.close()

        self.assertFalse(pet.complete_study_session())

        conn = database.get_connection()
        try:
            conn.execute(
                "UPDATE study_sessions SET started_at = started_at - ? WHERE completed = 0",
                (15 * 60,)
            )
            conn.commit()
        finally:
            conn.close()

        self.assertTrue(pet.complete_study_session())
        self.assertFalse(pet.complete_study_session())

        conn = database.get_connection()
        try:
            coins = conn.execute(
                "SELECT coins FROM pets WHERE id = 1"
            ).fetchone()["coins"]
            session = conn.execute(
                "SELECT completed, earned_coins FROM study_sessions"
            ).fetchone()
        finally:
            conn.close()

        self.assertEqual(coins, 5)
        self.assertEqual(session["completed"], 1)
        self.assertEqual(session["earned_coins"], 5)

    def test_daily_progress_uses_duration_rewards(self):
        durations = [15 * 60, 25 * 60, 45 * 60]
        rewards = [5, 10, 15]

        for duration, reward in zip(durations, rewards):
            conn = database.get_connection()
            try:
                conn.execute("""
                    INSERT INTO study_sessions
                        (started_at, completed, completed_at,
                         duration_seconds, earned_coins)
                    VALUES (?, 1, ?, ?, ?)
                """, (
                    int(time.time()) - duration,
                    int(time.time()),
                    duration,
                    reward
                ))
                conn.commit()
            finally:
                conn.close()

        progress = pet.get_today_progress()
        self.assertEqual(progress["sessions"], 3)
        self.assertEqual(progress["minutes"], 85)
        self.assertEqual(progress["coins_earned"], 30)

    def test_older_completed_session_uses_legacy_reward(self):
        conn = database.get_connection()
        try:
            conn.execute("""
                INSERT INTO study_sessions
                    (started_at, completed, completed_at,
                     duration_seconds, earned_coins)
                VALUES (?, 1, ?, NULL, NULL)
            """, (int(time.time()) - 1500, int(time.time())))
            conn.commit()
        finally:
            conn.close()

        progress = pet.get_today_progress()
        self.assertEqual(progress["sessions"], 1)
        self.assertEqual(progress["minutes"], 25)
        self.assertEqual(progress["coins_earned"], 10)

    def test_migration_backfills_completed_sessions_with_ten_coins(self):
        conn = database.get_connection()
        try:
            conn.execute("DROP TABLE study_sessions")
            conn.execute("""
                CREATE TABLE study_sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    started_at INTEGER NOT NULL,
                    completed INTEGER NOT NULL DEFAULT 0,
                    completed_at INTEGER,
                    duration_seconds INTEGER
                )
            """)
            conn.execute("""
                INSERT INTO study_sessions
                    (started_at, completed, completed_at, duration_seconds)
                VALUES (?, 1, ?, 1500)
            """, (int(time.time()) - 1500, int(time.time())))
            conn.commit()
        finally:
            conn.close()

        database.init_db()

        conn = database.get_connection()
        try:
            columns = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(study_sessions)")
            }
            session = conn.execute(
                "SELECT earned_coins FROM study_sessions"
            ).fetchone()
        finally:
            conn.close()

        self.assertIn("earned_coins", columns)
        self.assertEqual(session["earned_coins"], 10)

    def test_feeding_still_costs_five_and_caps_happiness(self):
        conn = database.get_connection()
        try:
            conn.execute(
                "UPDATE pets SET coins = 20, happiness = 90 WHERE id = 1"
            )
            conn.commit()
        finally:
            conn.close()

        self.assertTrue(pet.feed_pet())

        conn = database.get_connection()
        try:
            mochi = conn.execute(
                "SELECT coins, happiness FROM pets WHERE id = 1"
            ).fetchone()
        finally:
            conn.close()

        self.assertEqual(mochi["coins"], 15)
        self.assertEqual(mochi["happiness"], 100)


if __name__ == "__main__":
    unittest.main()
