import sqlite3
import sys
import tempfile
import unittest
from datetime import date as real_date
from pathlib import Path
from unittest.mock import patch

from flask import Blueprint, Flask

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import database
import calendar_routes


class TestCalendarRoutes(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_db_path = database.DB_PATH
        database.DB_PATH = Path(self.temp_dir.name) / "calendar-test.db"
        database.init_db()

        self.app = Flask(
            "calendar_test",
            template_folder=str(
                Path(__file__).resolve().parent.parent / "templates"
            )
        )
        self.app.secret_key = "test-key"

        pet_bp = Blueprint("pet", __name__)
        pet_bp.add_url_rule("/pet", "pet_page", lambda: "pet")
        gpa_bp = Blueprint("gpa", __name__)
        gpa_bp.add_url_rule("/gpa", "gpa_page", lambda: "gpa")
        self.app.register_blueprint(pet_bp)
        self.app.register_blueprint(gpa_bp)
        self.app.register_blueprint(calendar_routes.calendar_bp)
        self.client = self.app.test_client()

        self.connection = database.get_connection()
        self.category_ids = {
            row["name"]: row["id"]
            for row in self.connection.execute(
                "SELECT id, name FROM event_categories"
            )
        }
        self.connection.close()

    def tearDown(self):
        database.DB_PATH = self.original_db_path
        self.temp_dir.cleanup()

    def add_event(self, title, event_date, event_time, category="Study"):
        return self.client.post(
            "/calendar/add",
            data={
                "title": title,
                "event_date": event_date,
                "event_time": event_time,
                "category_id": str(self.category_ids[category]),
                "action": "save_event"
            }
        )

    def test_today_indicator_is_independent_from_selected_date(self):
        class FixedDate(real_date):
            @classmethod
            def today(cls):
                return cls(2026, 12, 2)

        self.add_event("Today event", "2026-12-02", "09:00")

        with patch.object(calendar_routes, "date", FixedDate):
            response = self.client.get(
                "/calendar?year=2026&month=12&day=5"
            )

        html = response.get_data(as_text=True)
        self.assertIn('aria-label="2026-12-02, Today, 1 events"', html)
        self.assertIn('<span class="calendar-day-number today">2</span>', html)
        self.assertIn('<span class="calendar-event-dot" aria-hidden="true"></span>', html)
        self.assertIn('class="calendar-day selected"', html)
        self.assertIn('<span class="calendar-day-number">5</span>', html)

    def test_today_indicator_is_not_shown_in_another_month(self):
        class FixedDate(real_date):
            @classmethod
            def today(cls):
                return cls(2026, 12, 2)

        with patch.object(calendar_routes, "date", FixedDate):
            response = self.client.get(
                "/calendar?year=2027&month=1&day=5"
            )

        html = response.get_data(as_text=True)
        self.assertNotIn(", Today", html)
        self.assertNotIn("calendar-day-number today", html)

    def test_selecting_today_keeps_today_circle_and_selected_outline(self):
        class FixedDate(real_date):
            @classmethod
            def today(cls):
                return cls(2026, 12, 2)

        with patch.object(calendar_routes, "date", FixedDate):
            response = self.client.get(
                "/calendar?year=2026&month=12&day=2"
            )

        html = response.get_data(as_text=True)
        self.assertIn('class="calendar-day selected"', html)
        self.assertIn('<span class="calendar-day-number today">2</span>', html)
        self.assertIn('aria-label="2026-12-02, Today"', html)

    def test_selected_date_and_adjacent_events(self):
        self.add_event("Review", "2026-12-05", "09:00")
        response = self.client.get("/calendar?year=2026&month=12&day=5")
        html = response.get_data(as_text=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn("Saturday, December 5, 2026", html)
        self.assertIn("Review", html)
        self.assertIn("9:00 AM", html)
        self.assertIn("aria-current=\"date\"", html)
        self.assertNotIn("Events for 2026-12-05", html)

    def test_time_display_handles_midnight_noon_and_all_day(self):
        self.assertEqual(calendar_routes.format_event_time("00:00"), "12:00 AM")
        self.assertEqual(calendar_routes.format_event_time("09:00"), "9:00 AM")
        self.assertEqual(calendar_routes.format_event_time("12:00"), "12:00 PM")
        self.assertEqual(calendar_routes.format_event_time("15:30"), "3:30 PM")
        self.assertEqual(calendar_routes.format_event_time("23:59"), "11:59 PM")
        self.assertEqual(calendar_routes.format_event_time(None), "All day")

    def test_selected_day_renders_all_day_event(self):
        self.add_event("Study block", "2026-12-05", "")
        response = self.client.get("/calendar?year=2026&month=12&day=5")
        self.assertIn(b"Study block", response.data)
        self.assertIn(b"All day", response.data)

    def test_add_edit_and_delete_event(self):
        response = self.add_event("Exam", "2026-12-06", "15:30", "Deadline")
        self.assertEqual(response.status_code, 302)

        conn = database.get_connection()
        event = conn.execute(
            "SELECT id, event_time FROM events WHERE title = ?", ("Exam",)
        ).fetchone()
        conn.close()
        event_id = event["id"]
        self.assertEqual(event["event_time"], "15:30")

        response = self.client.post(
            f"/calendar/edit/{event_id}",
            data={
                "title": "Final Exam",
                "event_date": "2026-12-07",
                "event_time": "12:00",
                "category_id": str(self.category_ids["Personal"]),
                "action": "save_event"
            }
        )
        self.assertEqual(response.status_code, 302)

        conn = database.get_connection()
        updated = conn.execute(
            "SELECT title, event_date, event_time, category_id FROM events WHERE id = ?",
            (event_id,)
        ).fetchone()
        conn.close()
        self.assertEqual(updated["title"], "Final Exam")
        self.assertEqual(updated["event_date"], "2026-12-07")
        self.assertEqual(updated["event_time"], "12:00")
        self.assertEqual(updated["category_id"], self.category_ids["Personal"])

        response = self.client.post(f"/calendar/delete/{event_id}")
        self.assertEqual(response.status_code, 302)
        conn = database.get_connection()
        remaining = conn.execute(
            "SELECT id FROM events WHERE id = ?", (event_id,)
        ).fetchone()
        conn.close()
        self.assertIsNone(remaining)

    def test_inline_category_creation_preserves_event_draft(self):
        response = self.client.post(
            "/calendar/add",
            data={
                "title": "Draft exam",
                "event_date": "2026-12-05",
                "event_time": "23:59",
                "category_id": "__new_category__",
                "new_category_name": "  Exam   Prep  ",
                "action": "create_category"
            }
        )
        html = response.get_data(as_text=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn('value="Draft exam"', html)
        self.assertIn('value="2026-12-05"', html)
        self.assertIn('value="23:59"', html)
        self.assertIn("Category created and selected", html)
        self.assertRegex(html, r'<option value="4"\s+selected>')

        conn = database.get_connection()
        category = conn.execute(
            "SELECT id, name FROM event_categories WHERE name = ?",
            ("Exam Prep",)
        ).fetchone()
        event_count = conn.execute("SELECT COUNT(*) FROM events").fetchone()[0]
        conn.close()
        self.assertIsNotNone(category)
        self.assertEqual(event_count, 0)
        self.assertRegex(
            html,
            rf'<option value="{category["id"]}"\s+selected>'
        )

    def test_category_duplicate_ignores_case_and_extra_spaces(self):
        self.client.post(
            "/calendar/add",
            data={
                "title": "First draft",
                "event_date": "2026-12-05",
                "event_time": "",
                "category_id": "__new_category__",
                "new_category_name": "Exam Prep",
                "action": "create_category"
            }
        )

        response = self.client.post(
            "/calendar/add",
            data={
                "title": "Second draft",
                "event_date": "2026-12-06",
                "event_time": "10:15",
                "category_id": "__new_category__",
                "new_category_name": "  eXaM   pReP  ",
                "action": "create_category"
            }
        )
        html = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 400)
        self.assertIn("This category already exists.", html)
        self.assertIn('value="Second draft"', html)
        self.assertIn('value="2026-12-06"', html)
        self.assertIn('value="10:15"', html)
        self.assertIn("open", html)

    def test_event_validation_error_keeps_form_open_and_values(self):
        response = self.client.post(
            "/calendar/add",
            data={
                "title": "",
                "event_date": "2026-12-05",
                "event_time": "08:30",
                "category_id": str(self.category_ids["Study"]),
                "action": "save_event"
            }
        )
        html = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 400)
        self.assertIn("Please enter an event title.", html)
        self.assertIn('value="2026-12-05"', html)
        self.assertIn('value="08:30"', html)
        self.assertIn("<details class=\"calendar-event-disclosure\" open>", html)

    def test_month_navigation_handles_december_and_january(self):
        december = self.client.get("/calendar?year=2026&month=12&day=31")
        january = self.client.get("/calendar?year=2027&month=1&day=1")

        self.assertIn("year=2027&amp;month=1&amp;day=1", december.get_data(as_text=True))
        self.assertIn("year=2026&amp;month=12&amp;day=1", january.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
