#calendar feature

import calendar
import sqlite3
from datetime import date, datetime

from flask import (
    Blueprint, abort, redirect,
    render_template, request, url_for
)

from database import get_connection


# Create the Calendar Blueprint
calendar_bp = Blueprint("calendar", __name__)


# Validate event inputs

def validate_event(title, event_date, event_time, category_id):
    """Check event information before saving."""

    title = (title or "").strip()
    event_date = (event_date or "").strip()
    event_time = (event_time or "").strip()

    # Title cannot be empty
    if not title:
        raise ValueError("Please enter an event title.")

    if len(title) > 200:
        raise ValueError("Title must be 200 characters or less.")

    # Check if the date is valid
    try:
        parsed_date = date.fromisoformat(event_date)

        if parsed_date.isoformat() != event_date:
            raise ValueError

    except ValueError:
        raise ValueError(
            "Enter a valid date in YYYY-MM-DD format."
        ) from None

    # Time is optional, but must be valid if provided
    if event_time:
        try:
            parsed_time = datetime.strptime(
                event_time, "%H:%M"
            )

            if parsed_time.strftime("%H:%M") != event_time:
                raise ValueError

        except ValueError:
            raise ValueError(
                "Enter a valid time in HH:MM format."
            ) from None

    # Check category ID
    try:
        category_id = int(category_id)

    except (TypeError, ValueError):
        raise ValueError(
            "Please select a valid category."
        ) from None

    if category_id <= 0:
        raise ValueError("Please select a valid category.")

    # Confirm category exists in SQLite
    conn = get_connection()

    try:
        found = conn.execute(
            "SELECT 1 FROM event_categories WHERE id = ?",
            (category_id,)
        ).fetchone()

    finally:
        conn.close()

    if found is None:
        raise ValueError(
            "The selected category does not exist."
        )

    return title, event_date, event_time or None, category_id

# preserve from inputs

def event_form_values():
    """Remember user inputs if validation fails."""

    return {
        "title": request.form.get("title", ""),
        "event_date": request.form.get("event_date", ""),
        "event_time": request.form.get("event_time", ""),
        "category_id": request.form.get("category_id", "")
    }


def format_event_time(event_time):
    """Format stored HH:MM times for display without changing storage."""
    if not event_time:
        return "All day"

    parsed = datetime.strptime(event_time, "%H:%M")
    hour = parsed.hour % 12 or 12
    period = "AM" if parsed.hour < 12 else "PM"
    return f"{hour}:{parsed.minute:02d} {period}"


def create_category(name):
    """Create a normalized category and return its database ID."""
    name = " ".join((name or "").split())

    if not name:
        raise ValueError("Please enter a category name.")

    if len(name) > 50:
        raise ValueError("Category name must be 50 characters or less.")

    conn = get_connection()

    try:
        existing_categories = conn.execute(
            "SELECT id, name FROM event_categories"
        ).fetchall()

        normalized_name = name.casefold()
        for category in existing_categories:
            existing_name = " ".join(category["name"].split())
            if existing_name.casefold() == normalized_name:
                raise ValueError("This category already exists.")

        cursor = conn.execute(
            "INSERT INTO event_categories (name) VALUES (?)",
            (name,)
        )
        conn.commit()
        return cursor.lastrowid

    except sqlite3.IntegrityError:
        conn.rollback()
        raise ValueError("This category already exists.") from None

    finally:
        conn.close()


# Date and redirect helpers

def calendar_location(raw_date=None):
    """Return a valid date, or today's date."""

    try:
        if raw_date:
            return date.fromisoformat(raw_date)

        return date.today()

    except (TypeError, ValueError):
        return date.today()


def calendar_redirect(event_date=None):
    """Return to the relevant Calendar date."""

    chosen = calendar_location(event_date)

    return redirect(url_for(
        "calendar.calendar_page",
        year=chosen.year,
        month=chosen.month,
        day=chosen.day
    ))


# Prepare calendar page data

def render_calendar(
    year, month, day,
    error=None,
    form_values=None,
    edit_event=None,
    category_notice="",
    category_draft="",
    show_event_form=False,
    status=200
):
    """Prepare Calendar data for the HTML template."""

    # Validate year and month
    if not (1 <= year <= 9999 and 1 <= month <= 12):
        abort(400, description="Invalid calendar month or year.")

    # Validate the selected day
    try:
        selected = date(year, month, day)

    except ValueError:
        selected = date(year, month, 1)

    # Generate Monday-first calendar weeks
    cal = calendar.Calendar(firstweekday=0)
    weeks = cal.monthdayscalendar(year, month)

    # Calculate previous month
    if month == 1:
        previous = (year - 1, 12)
    else:
        previous = (year, month - 1)

    # Calculate next month
    if month == 12:
        following = (year + 1, 1)
    else:
        following = (year, month + 1)

    # Handle supported year boundaries
    if previous[0] < 1:
        previous = None

    if following[0] > 9999:
        following = None

    # Load categories and monthly events
    conn = get_connection()

    try:
        categories = conn.execute("""
            SELECT id, name
            FROM event_categories
            ORDER BY name COLLATE NOCASE
        """).fetchall()

        events = conn.execute("""
            SELECT
                events.*,
                event_categories.name AS category_name
            FROM events
            JOIN event_categories
                ON events.category_id = event_categories.id
            WHERE substr(events.event_date, 1, 7) = ?
            ORDER BY
                events.event_date,
                events.event_time,
                events.id
        """, (f"{year:04d}-{month:02d}",)).fetchall()

    except sqlite3.Error:
        abort(500, description="Unable to load calendar data.")

    finally:
        conn.close()

    # Filter events for the selected date
    daily_events = [
        dict(event, display_time=format_event_time(event["event_time"]))
        for event in events
        if event["event_date"] == selected.isoformat()
    ]

    selected_date_display = (
        selected.strftime("%A, %B ")
        + str(selected.day)
        + selected.strftime(", %Y")
    )
    today_date = date.today().isoformat()

    # Send data to HTML
    return render_template(
        "calendar.html",
        year=year,
        month=month,
        month_name=calendar.month_name[month],
        weeks=weeks,
        prev_year=previous[0] if previous else None,
        prev_month=previous[1] if previous else None,
        next_year=following[0] if following else None,
        next_month=following[1] if following else None,
        selected_date=selected.isoformat(),
        today_date=today_date,
        events=events,
        daily_events=daily_events,
        selected_date_display=selected_date_display,
        categories=categories,
        error=error,
        form_values=form_values or {},
        edit_event=edit_event,
        category_notice=category_notice,
        category_draft=category_draft,
        show_event_form=show_event_form or edit_event is not None
    ), status


# Display calendar

@calendar_bp.route("/calendar")
def calendar_page():
    """Display the selected month."""

    today = date.today()

    year = request.args.get(
        "year", today.year, type=int
    )

    month = request.args.get(
        "month", today.month, type=int
    )

    day = request.args.get(
        "day", 1, type=int
    )

    return render_calendar(year, month, day)


def create_category_for_form(
    selected, values, category_name, edit_event=None
):
    """Create a category while keeping the event form as an unsaved draft."""
    values["category_id"] = "__new_category__"

    try:
        category_id = create_category(category_name)

    except ValueError as error:
        return render_calendar(
            selected.year,
            selected.month,
            selected.day,
            error=str(error),
            form_values=values,
            edit_event=edit_event,
            category_draft=category_name,
            show_event_form=True,
            status=400
        )

    except sqlite3.Error:
        return render_calendar(
            selected.year,
            selected.month,
            selected.day,
            error="Unable to add category. Please try again.",
            form_values=values,
            edit_event=edit_event,
            category_draft=category_name,
            show_event_form=True,
            status=500
        )

    values["category_id"] = str(category_id)
    values["new_category_name"] = ""

    return render_calendar(
        selected.year,
        selected.month,
        selected.day,
        form_values=values,
        edit_event=edit_event,
        category_notice="Category created and selected. Save the event when ready.",
        show_event_form=True
    )


# Add event

@calendar_bp.route("/calendar/add", methods=["POST"])
def add_event():
    """Validate and save a new event."""

    values = event_form_values()
    selected = calendar_location(values["event_date"])

    if request.form.get("action") == "create_category":
        return create_category_for_form(
            selected, values, request.form.get("new_category_name", "")
        )

    try:
        title, event_date, event_time, category_id = (
            validate_event(**values)
        )

    except ValueError as error:
        return render_calendar(
            selected.year,
            selected.month,
            selected.day,
            error=str(error),
            form_values=values,
            show_event_form=True,
            status=400
        )

    conn = get_connection()

    try:
        conn.execute("""
            INSERT INTO events
                (title, event_date, event_time, category_id)
            VALUES (?, ?, ?, ?)
        """, (
            title, event_date, event_time, category_id
        ))

        conn.commit()

    except sqlite3.Error:
        conn.rollback()

        return render_calendar(
            selected.year,
            selected.month,
            selected.day,
            error="Unable to save event. Please try again.",
            form_values=values,
            show_event_form=True,
            status=500
        )

    finally:
        conn.close()

    return calendar_redirect(event_date)


# Edit event

@calendar_bp.route(
    "/calendar/edit/<int:event_id>",
    methods=["GET", "POST"]
)
def edit_event(event_id):
    """Display edit form or update an existing event."""

    conn = get_connection()

    try:
        event = conn.execute(
            "SELECT * FROM events WHERE id = ?",
            (event_id,)
        ).fetchone()

    except sqlite3.Error:
        abort(500, description="Unable to load event.")

    finally:
        conn.close()

    if event is None:
        abort(404)

    # GET: Display event details for editing
    if request.method == "GET":
        selected = date.fromisoformat(event["event_date"])

        return render_calendar(
            selected.year,
            selected.month,
            selected.day,
            edit_event=event
        )

    # POST: Update the event
    values = event_form_values()

    selected = calendar_location(
        values["event_date"] or event["event_date"]
    )

    if request.form.get("action") == "create_category":
        return create_category_for_form(
            selected,
            values,
            request.form.get("new_category_name", ""),
            edit_event=event
        )

    try:
        title, event_date, event_time, category_id = (
            validate_event(**values)
        )

    except ValueError as error:
        return render_calendar(
            selected.year,
            selected.month,
            selected.day,
            error=str(error),
            form_values=values,
            edit_event=event,
            show_event_form=True,
            status=400
        )

    conn = get_connection()

    try:
        conn.execute("""
            UPDATE events
            SET
                title = ?,
                event_date = ?,
                event_time = ?,
                category_id = ?
            WHERE id = ?
        """, (
            title,
            event_date,
            event_time,
            category_id,
            event_id
        ))

        conn.commit()

    except sqlite3.Error:
        conn.rollback()

        return render_calendar(
            selected.year,
            selected.month,
            selected.day,
            error="Unable to update event. Please try again.",
            form_values=values,
            edit_event=event,
            show_event_form=True,
            status=500
        )

    finally:
        conn.close()

    return calendar_redirect(event_date)


# Delete event

@calendar_bp.route(
    "/calendar/delete/<int:event_id>",
    methods=["POST"]
)
def delete_event(event_id):
    """Delete an existing event."""

    conn = get_connection()

    try:
        event = conn.execute(
            "SELECT event_date FROM events WHERE id = ?",
            (event_id,)
        ).fetchone()

        if event is None:
            abort(404)

        conn.execute(
            "DELETE FROM events WHERE id = ?",
            (event_id,)
        )

        conn.commit()

    except sqlite3.Error:
        conn.rollback()
        abort(500, description="Unable to delete event.")

    finally:
        conn.close()

    return calendar_redirect(event["event_date"])


# Add custom category

@calendar_bp.route(
    "/calendar/categories/add",
    methods=["POST"]
)
def add_category():
    """Add a new user-defined category."""

    name = request.form.get("name", "")
    selected = calendar_location(
        request.form.get("selected_date")
    )

    try:
        create_category(name)
    except ValueError as error:
        return render_calendar(
            selected.year,
            selected.month,
            selected.day,
            error=str(error),
            category_draft=name,
            status=400
        )
    except sqlite3.Error:
        return render_calendar(
            selected.year,
            selected.month,
            selected.day,
            error="Unable to add category. Please try again.",
            category_draft=name,
            status=500
        )

    return calendar_redirect(selected.isoformat())
