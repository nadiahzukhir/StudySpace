"""Tests for tasks.py. Run from the project root:  python -m unittest tests.test_tasks -v"""

import os
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import database
import tasks
from app import app


def days(n):
    return (date.today() + timedelta(days=n)).isoformat()


class TaskTests(unittest.TestCase):
    def setUp(self):
        # Use a temporary database so real data is never touched
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.tmp.close()
        database.DB_PATH = Path(self.tmp.name)
        database.init_db()
        conn = database.get_connection()
        conn.execute("INSERT INTO courses (name, code) VALUES ('Python Programming II', 'COSE102')")
        conn.commit()
        conn.close()
        self.client = app.test_client()

    def tearDown(self):
        os.unlink(self.tmp.name)

    def add(self, **over):
        data = {"title": "Assignment 1", "course_id": "1",
                "deadline": days(5), "priority": "High"}
        data.update(over)
        return self.client.post("/tasks/add", data=data)

    def test_add_task(self):
        self.add()
        all_tasks = tasks.get_all_tasks()
        self.assertEqual(len(all_tasks), 1)
        self.assertEqual(all_tasks[0]["status"], "Pending")

    def test_empty_title_rejected(self):
        self.add(title="   ")
        self.assertEqual(len(tasks.get_all_tasks()), 0)

    def test_bad_deadline_rejected(self):
        self.add(deadline="not-a-date")
        self.add(deadline="2026-02-31")
        self.assertEqual(len(tasks.get_all_tasks()), 0)

    def test_bad_priority_rejected(self):
        self.add(priority="Urgent")
        self.assertEqual(len(tasks.get_all_tasks()), 0)

    def test_edit_task(self):
        self.add()
        self.client.post("/tasks/1/edit", data={
            "title": "Updated", "course_id": "1",
            "deadline": days(9), "priority": "Low"})
        t = tasks.get_task(1)
        self.assertEqual((t["title"], t["priority"]), ("Updated", "Low"))

    def test_toggle_status_saved(self):
        self.add()
        self.client.post("/tasks/1/toggle")
        self.assertEqual(tasks.get_task(1)["status"], "Completed")
        self.client.post("/tasks/1/toggle")
        self.assertEqual(tasks.get_task(1)["status"], "Pending")

    def test_delete_task(self):
        self.add()
        self.client.post("/tasks/1/delete")
        self.assertEqual(len(tasks.get_all_tasks()), 0)

    def test_sorted_by_deadline_completed_last(self):
        self.add(title="Late", deadline=days(10))
        self.add(title="Early", deadline=days(1))
        self.add(title="Done", deadline=days(0))
        self.client.post("/tasks/3/toggle")
        titles = [t["title"] for t in tasks.get_all_tasks()]
        self.assertEqual(titles, ["Early", "Late", "Done"])

    def test_overdue_detected(self):
        self.add(title="Old", deadline=days(-3))
        self.add(title="New", deadline=days(3))
        flags = {t["title"]: t["overdue"] for t in tasks.get_all_tasks()}
        self.assertEqual(flags, {"Old": True, "New": False})

    def test_completed_task_not_overdue(self):
        self.add(deadline=days(-3))
        self.client.post("/tasks/1/toggle")
        self.assertFalse(tasks.get_all_tasks()[0]["overdue"])

    def test_pages_load(self):
        self.add()
        self.assertEqual(self.client.get("/tasks").status_code, 200)
        self.assertEqual(self.client.get("/tasks/1/edit").status_code, 200)

    def test_dashboard_numbers_update(self):
        self.add()
        self.client.post("/tasks/1/toggle")
        import dashboard
        self.assertEqual(dashboard.get_task_stats(), (1, 0, 1))


if __name__ == "__main__":
    unittest.main()
