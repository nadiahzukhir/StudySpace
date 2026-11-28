"""
tasks.py - Task & Assignment Management (Member 3)

Features: add, view, edit, delete, mark completed, deadline tracking.
"""

import sqlite3
from datetime import date, datetime

from flask import Blueprint, redirect, render_template, request, url_for

from database import get_connection

tasks_bp = Blueprint("tasks", __name__)

PRIORITIES = ["High", "Medium", "Low"]


# ---------------------------------------------------------
# Validation
# ---------------------------------------------------------
def validate_task(title, course_id, deadline, priority):
    """Check the form data. Returns a list of error messages (empty = OK)."""
    errors = []

    if title.strip() == "":
        errors.append("Task title cannot be empty.")

    if not course_id.isdigit():
        errors.append("Please select a course.")

    try:
        datetime.strptime(deadline, "%Y-%m-%d")   # must look like 2026-12-31
    except ValueError:
        errors.append("Please enter a valid deadline.")

    if priority not in PRIORITIES:
        errors.append("Priority must be High, Medium or Low.")

    return errors


# ---------------------------------------------------------
# Database functions
# ---------------------------------------------------------
def get_courses():
    conn = get_connection()
    try:
        return conn.execute("SELECT id, name, code FROM courses").fetchall()
    finally:
        conn.close()


def get_all_tasks():
    """Get every task. Pending first, ordered by earliest deadline."""
    conn = get_connection()
    try:
        rows = conn.execute("""
            SELECT tasks.*, courses.code AS course_code
            FROM tasks
            JOIN courses ON tasks.course_id = courses.id
            ORDER BY (tasks.status = 'Completed'), tasks.deadline
        """).fetchall()
    finally:
        conn.close()

    # Mark pending tasks whose deadline is before today as overdue
    today = date.today().isoformat()
    tasks = []
    for row in rows:
        task = dict(row)
        task["overdue"] = task["status"] == "Pending" and task["deadline"] < today
        tasks.append(task)
    return tasks


def get_task(task_id):
    conn = get_connection()
    try:
        return conn.execute(
            "SELECT * FROM tasks WHERE id = ?", (task_id,)
        ).fetchone()
    finally:
        conn.close()


def run_query(sql, values):
    """Run an INSERT / UPDATE / DELETE and save the change."""
    conn = get_connection()
    try:
        conn.execute(sql, values)
        conn.commit()
    finally:
        conn.close()


# ---------------------------------------------------------
# Page + routes
# ---------------------------------------------------------
def show_page(errors=None, form=None, editing_id=None):
    """Show tasks.html with the task list and the add/edit form."""
    try:
        tasks = get_all_tasks()
        courses = get_courses()
    except sqlite3.Error:
        tasks, courses = [], []
        errors = (errors or []) + ["Could not read the database."]

    return render_template(
        "tasks.html",
        tasks=tasks,
        courses=courses,
        priorities=PRIORITIES,
        errors=errors or [],
        form=form or {},
        editing_id=editing_id,
    )


@tasks_bp.route("/tasks")
def tasks_page():
    return show_page()


@tasks_bp.route("/tasks/add", methods=["POST"])
def add_task():
    f = request.form
    errors = validate_task(f.get("title", ""), f.get("course_id", ""),
                           f.get("deadline", ""), f.get("priority", ""))
    if errors:
        return show_page(errors=errors, form=f)

    try:
        run_query(
            "INSERT INTO tasks (course_id, title, deadline, priority, status) "
            "VALUES (?, ?, ?, ?, 'Pending')",
            (f["course_id"], f["title"].strip(), f["deadline"], f["priority"]),
        )
    except sqlite3.Error:
        return show_page(errors=["Could not save the task."], form=f)

    return redirect(url_for("tasks.tasks_page"))


@tasks_bp.route("/tasks/<int:task_id>/edit", methods=["GET", "POST"])
def edit_task(task_id):
    task = get_task(task_id)
    if task is None:
        return redirect(url_for("tasks.tasks_page"))

    # GET: show the form filled with the current values
    if request.method == "GET":
        return show_page(form=dict(task), editing_id=task_id)

    # POST: save the changes
    f = request.form
    errors = validate_task(f.get("title", ""), f.get("course_id", ""),
                           f.get("deadline", ""), f.get("priority", ""))
    if errors:
        return show_page(errors=errors, form=f, editing_id=task_id)

    try:
        run_query(
            "UPDATE tasks SET title = ?, course_id = ?, deadline = ?, "
            "priority = ? WHERE id = ?",
            (f["title"].strip(), f["course_id"], f["deadline"],
             f["priority"], task_id),
        )
    except sqlite3.Error:
        return show_page(errors=["Could not update the task."],
                         form=f, editing_id=task_id)

    return redirect(url_for("tasks.tasks_page"))


@tasks_bp.route("/tasks/<int:task_id>/delete", methods=["POST"])
def delete_task(task_id):
    try:
        run_query("DELETE FROM tasks WHERE id = ?", (task_id,))
    except sqlite3.Error:
        return show_page(errors=["Could not delete the task."])
    return redirect(url_for("tasks.tasks_page"))


@tasks_bp.route("/tasks/<int:task_id>/toggle", methods=["POST"])
def toggle_task(task_id):
    task = get_task(task_id)
    if task is not None:
        # Switch between Pending and Completed
        new_status = "Pending" if task["status"] == "Completed" else "Completed"
        try:
            run_query("UPDATE tasks SET status = ? WHERE id = ?",
                      (new_status, task_id))
        except sqlite3.Error:
            return show_page(errors=["Could not update the status."])
    return redirect(url_for("tasks.tasks_page"))
