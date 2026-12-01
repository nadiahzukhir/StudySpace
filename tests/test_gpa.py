
import unittest
import sys
import sqlite3
import tempfile
from pathlib import Path
from unittest.mock import patch

from flask import Flask

# Allow Python to import gpa.py from the main project folder
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import gpa
from gpa import calculate_gpa, calculate_gpa_stats


class TestGPACalculator(unittest.TestCase):

    # Test 1: Normal GPA calculation
    def test_normal_gpa(self):
        courses = [
            {"grade": "A+", "credits": 3},
            {"grade": "B+", "credits": 3}
        ]

        result = calculate_gpa(courses)
        self.assertEqual(result, 4.00)

    # Test 2: Different credit hours
    def test_weighted_gpa(self):
        courses = [
            {"grade": "A+", "credits": 3},
            {"grade": "A", "credits": 2}
        ]

        result = calculate_gpa(courses)
        self.assertEqual(result, 4.30)

    # Test 3: Pass/Fail courses should be excluded
    def test_pass_fail(self):
        courses = [
            {"grade": "A+", "credits": 3},
            {"grade": "Pass", "credits": 2},
            {"grade": "Fail", "credits": 2}
        ]

        result = calculate_gpa(courses)
        self.assertEqual(result, 4.50)

    # Test 4: All courses are Pass/Fail
    def test_only_pass_fail(self):
        courses = [
            {"grade": "Pass", "credits": 3},
            {"grade": "Fail", "credits": 2}
        ]

        result = calculate_gpa(courses)
        self.assertEqual(result, 0.00)

    # Test 5: Invalid grade
    def test_invalid_grade(self):
        courses = [
            {"grade": "Z", "credits": 3}
        ]

        with self.assertRaises(ValueError):
            calculate_gpa(courses)

    # Test 6: Negative credit hours
    def test_negative_credits(self):
        courses = [
            {"grade": "A+", "credits": -3}
        ]

        with self.assertRaises(ValueError):
            calculate_gpa(courses)

    # Test 7: Zero credit hours
    def test_zero_credits(self):
        courses = [
            {"grade": "A", "credits": 0}
        ]

        with self.assertRaises(ValueError):
            calculate_gpa(courses)

    # Test 8: Non-numeric credit hours
    def test_invalid_credit_type(self):
        courses = [
            {"grade": "A+", "credits": "three"}
        ]

        with self.assertRaises(ValueError):
            calculate_gpa(courses)

    # Test 9: Empty course list
    def test_empty_courses(self):
        courses = []

        result = calculate_gpa(courses)
        self.assertEqual(result, 0.00)

    # Test 10: Regular graded F
    def test_letter_grade_f(self):
        courses = [
            {"grade": "A+", "credits": 3},
            {"grade": "F", "credits": 3}
        ]

        result = calculate_gpa(courses)
        self.assertEqual(result, 2.25)


class TestGPACalculatorRoutes(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "gpa-test.db"
        self.create_database()

        app = Flask(
            "gpa_test",
            template_folder=str(
                Path(__file__).resolve().parent.parent / "templates"
            )
        )
        app.register_blueprint(gpa.gpa_bp)
        app.add_url_rule(
            "/pet",
            endpoint="pet.pet_page",
            view_func=lambda: "pet"
        )
        self.client = app.test_client()
        self.connection_patch = patch("gpa.get_connection", self.connect)
        self.connection_patch.start()

    def tearDown(self):
        self.connection_patch.stop()
        self.temp_dir.cleanup()

    def connect(self):
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def create_database(self):
        connection = sqlite3.connect(self.database_path)
        connection.execute("""
            CREATE TABLE courses (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                code TEXT NOT NULL
            )
        """)
        connection.executemany(
            "INSERT INTO courses (id, name, code) VALUES (?, ?, ?)",
            [
                (1, "Programming", "CS101"),
                (2, "Databases", "CS202")
            ]
        )
        connection.commit()
        connection.close()

    def post_rows(self, rows):
        form_data = {
            "course_id": [row[0] for row in rows],
            "custom_name": [row[1] for row in rows],
            "credits": [row[2] for row in rows],
            "grade": [row[3] for row in rows]
        }
        return self.client.post("/gpa", data=form_data)

    def test_registered_courses_render_in_dropdown(self):
        response = self.client.get("/gpa")
        self.assertIn(b"CS101 \xe2\x80\x94 Programming", response.data)
        self.assertIn(b"CS202 \xe2\x80\x94 Databases", response.data)
        self.assertIn(b"Other / Custom Course", response.data)

    def test_registered_course_and_manual_credits(self):
        response = self.post_rows([("1", "", "4", "A")])
        self.assertIn(b"4.00 / 4.50", response.data)
        self.assertIn(b"Total graded credits: 4.00", response.data)
        self.assertIn(b"Graded courses included: 1", response.data)

    def test_custom_course_is_accepted(self):
        response = self.post_rows([("custom", "Independent Study", "2", "B+")])
        self.assertIn(b"3.50 / 4.50", response.data)
        self.assertRegex(
            response.get_data(as_text=True),
            r'<option value="custom"\s+selected>'
        )

    def test_duplicate_registered_course_is_rejected_and_preserved(self):
        response = self.post_rows([
            ("1", "", "3", "A"),
            ("1", "", "2", "B")
        ])
        self.assertIn(b"Select each registered course only once.", response.data)
        self.assertRegex(
            response.get_data(as_text=True),
            r'<option value="1"\s+selected>'
        )
        self.assertIn(b"value=\"2\"", response.data)

    def test_nonexistent_course_id_is_rejected(self):
        response = self.post_rows([("999", "", "3", "A")])
        self.assertIn(b"Select a registered course or choose a custom course.", response.data)
        self.assertIn(b"value=\"999\"", response.data)

    def test_empty_course_table_allows_custom_course(self):
        connection = self.connect()
        connection.execute("DELETE FROM courses")
        connection.commit()
        connection.close()

        response = self.client.get("/gpa")
        self.assertIn(b"Other / Custom Course", response.data)
        self.assertNotIn(b"CS101", response.data)

        response = self.post_rows([("custom", "External Course", "3", "A+")])
        self.assertIn(b"4.50 / 4.50", response.data)

    def test_pass_fail_credits_are_excluded_but_f_counts(self):
        response = self.post_rows([
            ("1", "", "3", "F"),
            ("2", "", "4", "Pass"),
            ("custom", "Exchange", "5", "Fail")
        ])
        self.assertIn(b"0.00 / 4.50", response.data)
        self.assertIn(b"Total graded credits: 3.00", response.data)
        self.assertIn(b"Graded courses included: 1", response.data)

    def test_all_pass_fail_shows_no_graded_credits(self):
        response = self.post_rows([
            ("1", "", "3", "Pass"),
            ("2", "", "4", "Fail")
        ])
        self.assertIn(b"No graded credits to calculate a GPA.", response.data)
        self.assertNotIn(b"0.00 / 4.50", response.data)

    def test_invalid_grade_preserves_all_entered_values(self):
        response = self.post_rows([("1", "", "2.5", "Z")])
        self.assertIn(b"Invalid grade: Z", response.data)
        self.assertIn(b"value=\"2.5\"", response.data)
        self.assertIn(b"Invalid grade (Z)", response.data)
        self.assertRegex(
            response.get_data(as_text=True),
            r'<option value="1"\s+selected>'
        )

    def test_registered_course_records_are_read_only(self):
        connection = self.connect()
        before = connection.execute(
            "SELECT id, name, code FROM courses ORDER BY id"
        ).fetchall()
        schema_before = connection.execute(
            "PRAGMA table_info(courses)"
        ).fetchall()
        connection.close()

        self.post_rows([("1", "", "3", "A"), ("custom", "Extra", "2", "B")])

        connection = self.connect()
        after = connection.execute(
            "SELECT id, name, code FROM courses ORDER BY id"
        ).fetchall()
        schema_after = connection.execute(
            "PRAGMA table_info(courses)"
        ).fetchall()
        connection.close()
        self.assertEqual([tuple(row) for row in before], [tuple(row) for row in after])
        self.assertEqual(
            [tuple(row) for row in schema_before],
            [tuple(row) for row in schema_after]
        )

    def test_stats_retain_regular_f_as_graded_credit(self):
        stats = calculate_gpa_stats([
            {"grade": "F", "credits": 3},
            {"grade": "Pass", "credits": 2}
        ])
        self.assertEqual(stats, {
            "gpa": 0.0,
            "graded_credits": 3,
            "graded_courses": 1
        })

    def test_all_pass_fail_stats_have_no_gpa(self):
        stats = calculate_gpa_stats([
            {"grade": "Pass", "credits": 3},
            {"grade": "Fail", "credits": 2}
        ])
        self.assertIsNone(stats["gpa"])
        self.assertEqual(stats["graded_credits"], 0)
        self.assertEqual(stats["graded_courses"], 0)


if __name__ == "__main__":
    unittest.main()
