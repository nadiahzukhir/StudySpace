
from flask import Blueprint, render_template, request, redirect, url_for, flash
from database import get_connection
import sqlite3

notes_bp = Blueprint("notes", __name__)


# 1. Display all notes
@notes_bp.route("/notes")
def notes_page():

    course_id = request.args.get("course_id", type=int)

    conn = get_connection()

    try:
        courses = conn.execute("""
            SELECT * FROM courses
            ORDER BY name
        """).fetchall()

        if course_id:
            notes = conn.execute("""
                SELECT notes.*, courses.name AS course_name,
                       courses.code AS course_code
                FROM notes
                JOIN courses ON notes.course_id = courses.id
                WHERE notes.course_id = ?
                ORDER BY notes.id DESC
            """, (course_id,)).fetchall()

        else:
            notes = conn.execute("""
                SELECT notes.*, courses.name AS course_name,
                       courses.code AS course_code
                FROM notes
                JOIN courses ON notes.course_id = courses.id
                ORDER BY courses.name, notes.id DESC
            """).fetchall()

        return render_template(
            "notes.html",
            notes=notes,
            courses=courses,
            selected_course_id=course_id
        )

    except sqlite3.Error:
        flash("Unable to load notes.", "error")

        return render_template(
            "notes.html",
            notes=[],
            courses=[],
            selected_course_id=None
        )

    finally:
        conn.close()


# 2. Create a new note
@notes_bp.route("/notes/add", methods=["POST"])
def add_note():

    course_id = request.form.get("course_id", type=int)
    title = request.form.get("title", "").strip()
    content = request.form.get("content", "").strip()

    if not course_id or not title or not content:
        flash("Please complete all note fields.", "error")
        return redirect(url_for("notes.notes_page"))

    conn = get_connection()

    try:
        course = conn.execute("""
            SELECT id FROM courses
            WHERE id = ?
        """, (course_id,)).fetchone()

        if course is None:
            flash("Please select a valid course.", "error")
            return redirect(url_for("notes.notes_page"))

        conn.execute("""
            INSERT INTO notes (course_id, title, content)
            VALUES (?, ?, ?)
        """, (course_id, title, content))

        conn.commit()

        flash("Note created successfully!", "success")

    except sqlite3.Error:
        conn.rollback()
        flash("Unable to create note.", "error")

    finally:
        conn.close()

    return redirect(
        url_for("notes.notes_page", course_id=course_id)
    )


# 3. View an individual note
@notes_bp.route("/notes/<int:note_id>")
def view_note(note_id):

    conn = get_connection()

    try:
        note = conn.execute("""
            SELECT notes.*, courses.name AS course_name,
                   courses.code AS course_code
            FROM notes
            JOIN courses ON notes.course_id = courses.id
            WHERE notes.id = ?
        """, (note_id,)).fetchone()

        if note is None:
            flash("Note not found.", "error")
            return redirect(url_for("notes.notes_page"))

        return render_template(
            "notes.html",
            notes=[],
            courses=[],
            selected_note=note
        )

    except sqlite3.Error:
        flash("Unable to open note.", "error")
        return redirect(url_for("notes.notes_page"))

    finally:
        conn.close()


# 4. Edit an existing note
@notes_bp.route(
    "/notes/edit/<int:note_id>",
    methods=["GET", "POST"]
)
def edit_note(note_id):

    conn = get_connection()

    try:
        note = conn.execute("""
            SELECT * FROM notes
            WHERE id = ?
        """, (note_id,)).fetchone()

        if note is None:
            flash("Note not found.", "error")
            return redirect(url_for("notes.notes_page"))

        if request.method == "POST":

            title = request.form.get("title", "").strip()
            content = request.form.get("content", "").strip()

            if not title or not content:
                flash(
                    "Title and content cannot be empty.",
                    "error"
                )

                return render_template(
                    "notes.html",
                    notes=[],
                    courses=[],
                    edit_note=note
                )

            conn.execute("""
                UPDATE notes
                SET title = ?, content = ?
                WHERE id = ?
            """, (title, content, note_id))

            conn.commit()

            flash("Note updated successfully!", "success")

            return redirect(
                url_for("notes.view_note", note_id=note_id)
            )

        return render_template(
            "notes.html",
            notes=[],
            courses=[],
            edit_note=note
        )

    except sqlite3.Error:
        conn.rollback()
        flash("Unable to update note.", "error")
        return redirect(url_for("notes.notes_page"))

    finally:
        conn.close()


# 5. Delete a note
@notes_bp.route(
    "/notes/delete/<int:note_id>",
    methods=["POST"]
)
def delete_note(note_id):

    conn = get_connection()

    try:
        cursor = conn.execute("""
            DELETE FROM notes
            WHERE id = ?
        """, (note_id,))

        conn.commit()

        if cursor.rowcount == 0:
            flash("Note not found.", "error")
        else:
            flash("Note deleted successfully!", "success")

    except sqlite3.Error:
        conn.rollback()
        flash("Unable to delete note.", "error")

    finally:
        conn.close()

    return redirect(url_for("notes.notes_page"))
