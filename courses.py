
from flask import Blueprint, render_template, request, redirect, url_for, flash
from database import get_connection
import sqlite3

courses_bp = Blueprint("courses", __name__)


# 1. Display all courses
@courses_bp.route("/courses")
def courses_page():

    conn = get_connection()

    try:
        courses = conn.execute("""
            SELECT courses.*,
                   COUNT(notes.id) AS note_count
            FROM courses
            LEFT JOIN notes
                ON courses.id = notes.course_id
            GROUP BY courses.id
            ORDER BY courses.id DESC
        """).fetchall()

        return render_template(
            "courses.html",
            courses=courses
        )

    except sqlite3.Error:
        flash("Unable to load courses.", "error")
        return render_template("courses.html", courses=[])

    finally:
        conn.close()


# 2. Add a new course
@courses_bp.route("/courses/add", methods=["POST"])
def add_course():

    name = request.form.get("name", "").strip()
    code = request.form.get("code", "").strip()

    if not name or not code:
        flash("Please enter both course name and code.", "error")
        return redirect(url_for("courses.courses_page"))

    conn = get_connection()

    try:
        conn.execute("""
            INSERT INTO courses (name, code)
            VALUES (?, ?)
        """, (name, code))

        conn.commit()

        flash("Course added successfully!", "success")

    except sqlite3.Error:
        conn.rollback()
        flash("Unable to add course.", "error")

    finally:
        conn.close()

    return redirect(url_for("courses.courses_page"))


# 3. View a course and its notes
@courses_bp.route("/courses/<int:course_id>")
def course_detail(course_id):

    conn = get_connection()

    try:
        course = conn.execute("""
            SELECT * FROM courses
            WHERE id = ?
        """, (course_id,)).fetchone()

        if course is None:
            flash("Course not found.", "error")
            return redirect(url_for("courses.courses_page"))

        notes = conn.execute("""
            SELECT * FROM notes
            WHERE course_id = ?
            ORDER BY id DESC
        """, (course_id,)).fetchall()

        return render_template(
            "courses.html",
            courses=[],
            selected_course=course,
            course_notes=notes
        )

    except sqlite3.Error:
        flash("Unable to open course.", "error")
        return redirect(url_for("courses.courses_page"))

    finally:
        conn.close()


# 4. Delete a course
@courses_bp.route(
    "/courses/delete/<int:course_id>",
    methods=["POST"]
)
def delete_course(course_id):

    conn = get_connection()

    try:
        cursor = conn.execute("""
            DELETE FROM courses
            WHERE id = ?
        """, (course_id,))

        conn.commit()

        if cursor.rowcount == 0:
            flash("Course not found.", "error")
        else:
            flash(
                "Course and associated notes and tasks deleted!",
                "success"
            )

    except sqlite3.Error:
        conn.rollback()
        flash("Unable to delete course.", "error")

    finally:
        conn.close()

    return redirect(url_for("courses.courses_page"))
