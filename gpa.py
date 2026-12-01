
# GPA Calculator for StudySpace
# Python calculation logic + Flask Blueprint

import math

from flask import Blueprint, render_template, request
from database import get_connection


# Create the GPA Calculator Blueprint
gpa_bp = Blueprint("gpa", __name__)


# Grade points based on a 4.5 grading scale
GRADE_POINTS = {
    "A+": 4.5,
    "A": 4.0,
    "B+": 3.5,
    "B": 3.0,
    "C+": 2.5,
    "C": 2.0,
    "D+": 1.0,
    "D": 1.0,
    "F": 0.0
}

# Correction: D+ should be 1.5
GRADE_POINTS["D+"] = 1.5

# All available grade options
GRADES = list(GRADE_POINTS.keys()) + ["Pass", "Fail"]
CUSTOM_COURSE = "custom"


# --------------------------------------------------
# 1. GPA CALCULATION FUNCTION
# --------------------------------------------------

def calculate_gpa(courses):
    """Calculate weighted GPA from a list of courses."""

    total_points = 0
    total_credits = 0

    for course in courses:
        grade = course["grade"]
        credits = course["credits"]

        # Validate credits first
        if isinstance(credits, bool) or not isinstance(
            credits, (int, float)
        ):
            raise ValueError("Credits must be a number.")

        if not math.isfinite(credits) or credits <= 0:
            raise ValueError(
                "Credits must be a positive number."
            )

        # Pass/Fail courses do not affect GPA
        if grade in {"Pass", "Fail"}:
            continue

        # Validate letter grade
        if grade not in GRADE_POINTS:
            raise ValueError(f"Invalid grade: {grade}")

        # Weighted grade points
        total_points += GRADE_POINTS[grade] * credits
        total_credits += credits

    # Prevent division by zero
    if total_credits == 0:
        return 0.0

    gpa = total_points / total_credits

    return round(gpa, 2)


def calculate_gpa_stats(courses):
    """Return GPA and the credits/courses included in that GPA."""
    gpa = calculate_gpa(courses)
    graded_courses = [
        course for course in courses
        if course["grade"] not in {"Pass", "Fail"}
    ]
    graded_credits = sum(
        course["credits"] for course in graded_courses
    )

    return {
        "gpa": gpa if graded_credits else None,
        "graded_credits": graded_credits,
        "graded_courses": len(graded_courses)
    }


def get_registered_courses():
    """Read the course choices shown by the GPA Calculator."""
    conn = get_connection()

    try:
        rows = conn.execute(
            "SELECT id, name, code FROM courses ORDER BY name, code"
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


# --------------------------------------------------
# 2. FLASK ROUTE
# --------------------------------------------------

@gpa_bp.route("/gpa", methods=["GET", "POST"])
def gpa_page():
    """Display the GPA Calculator and handle submissions."""

    registered_courses = get_registered_courses()
    registered_by_id = {
        str(course["id"]): course for course in registered_courses
    }
    course_rows = [{
        "course_id": "",
        "custom_name": "",
        "credits": "3",
        "grade": "A+"
    }]
    result = None
    error = None

    # POST means the user submitted the form
    if request.method == "POST":
        course_ids = request.form.getlist("course_id")
        custom_names = request.form.getlist("custom_name")
        credits_list = request.form.getlist("credits")
        grades = request.form.getlist("grade")
        row_count = max(
            len(course_ids), len(custom_names), len(credits_list), len(grades)
        )
        course_rows = []

        for index in range(row_count):
            course_rows.append({
                "course_id": course_ids[index] if index < len(course_ids) else "",
                "custom_name": custom_names[index] if index < len(custom_names) else "",
                "credits": credits_list[index] if index < len(credits_list) else "",
                "grade": grades[index] if index < len(grades) else "A+"
            })

        if not row_count or not (
            len(course_ids) == len(custom_names) == len(credits_list) == len(grades)
        ):
            error = "Invalid course form."

        elif row_count > 30:
            error = "Maximum 30 courses allowed."

        else:
            try:
                calculation_courses = []
                selected_course_ids = set()

                for row in course_rows:
                    course_id = row["course_id"]

                    if course_id == CUSTOM_COURSE:
                        name = row["custom_name"].strip()
                        if not name:
                            raise ValueError(
                                "Custom course name cannot be empty."
                            )
                    elif course_id in registered_by_id:
                        if course_id in selected_course_ids:
                            raise ValueError(
                                "Select each registered course only once."
                            )
                        selected_course_ids.add(course_id)
                        name = registered_by_id[course_id]["name"]
                    else:
                        raise ValueError(
                            "Select a registered course or choose a custom course."
                        )

                    grade = row["grade"]
                    if grade not in GRADES:
                        raise ValueError(
                            f"Invalid grade: {grade}"
                        )

                    credits = float(row["credits"])

                    if not math.isfinite(credits) or credits <= 0:
                        raise ValueError(
                            "Credits must be a positive number."
                        )

                    calculation_courses.append({
                        "name": name.strip(),
                        "credits": credits,
                        "grade": grade
                    })

                result = calculate_gpa_stats(calculation_courses)

            except (ValueError, OverflowError) as exc:
                error = str(exc)

    return render_template(
        "gpa.html",
        course_rows=course_rows,
        registered_courses=registered_courses,
        registered_course_ids=set(registered_by_id),
        grades=GRADES,
        custom_course=CUSTOM_COURSE,
        result=result,
        error=error
    )


# --------------------------------------------------
# 3. TEST CALCULATION DIRECTLY
# --------------------------------------------------

if __name__ == "__main__":

    sample_courses = [
        {"name": "Python Programming II",
         "credits": 3, "grade": "A+"},

        {"name": "Database Systems",
         "credits": 3, "grade": "B+"},

        {"name": "Deep Learning",
         "credits": 3, "grade": "A"},

        {"name": "Independent Study",
         "credits": 2, "grade": "Pass"}
    ]

    result = calculate_gpa(sample_courses)

    print(f"Semester GPA: {result:.2f}")
