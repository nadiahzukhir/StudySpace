import time
from flask import Blueprint, render_template, redirect, url_for, request, make_response
from database import get_connection
from datetime import datetime, timedelta

# Create a blueprint for Study Buddy
pet_bp = Blueprint("pet", __name__)

# Backward-compatible default for the existing timer and tests
STUDY_DURATION = 25 * 60
STUDY_REWARD = 10

# Frontend may submit only a duration key; rewards stay server-controlled
STUDY_OPTIONS = {
    15 * 60: 5,
    25 * 60: 10,
    45 * 60: 15,
    60 * 60: 20
}


def get_study_reward(duration_seconds):
    """Return the server-controlled reward for a valid duration."""
    if isinstance(duration_seconds, bool):
        return None

    try:
        duration_seconds = int(duration_seconds)
    except (TypeError, ValueError):
        return None

    return STUDY_OPTIONS.get(duration_seconds)


# Get Mochi's info from the database
def get_pet():
    conn = get_connection()

    try:
        pet = conn.execute(
            "SELECT * FROM pets WHERE id = 1"
        ).fetchone()

        return dict(pet) if pet else None

    finally:
        conn.close()


# Feed Mochi using 5 coins
def feed_pet():
    conn = get_connection()

    try:
        # Spend 5 coins and increase happiness by 15
        cursor = conn.execute("""
            UPDATE pets
            SET coins = coins - 5,
                happiness = MIN(happiness + 15, 100)
            WHERE id = 1 AND coins >= 5
        """)

        conn.commit()
        return cursor.rowcount > 0

    finally:
        conn.close()


# Get the latest unfinished study session
def get_active_session():
    conn = get_connection()

    try:
        session = conn.execute("""
            SELECT * FROM study_sessions
            WHERE completed = 0
            ORDER BY id DESC
            LIMIT 1
        """).fetchone()

        return dict(session) if session else None

    finally:
        conn.close()


# Start a new study session
def start_study_session(duration_seconds=STUDY_DURATION):
    reward = get_study_reward(duration_seconds)

    if reward is None:
        return False

    conn = get_connection()

    try:
        # Check whether a study session is already running
        existing = conn.execute("""
            SELECT id FROM study_sessions
            WHERE completed = 0
            LIMIT 1
        """).fetchone()

        if existing:
            return False

        conn.execute("""
            INSERT INTO study_sessions
                (started_at, duration_seconds, earned_coins)
            VALUES (?, ?, NULL)
        """, (int(time.time()), int(duration_seconds)))

        conn.commit()
        return True

    finally:
        conn.close()


# Complete studying and earn coins
def complete_study_session():
    conn = get_connection()

    try:
        session = conn.execute("""
            SELECT * FROM study_sessions
            WHERE completed = 0
            ORDER BY id DESC
            LIMIT 1
        """).fetchone()

        if not session:
            return False

        current_time = int(time.time())
        elapsed = current_time - session["started_at"]

        required_duration = session["duration_seconds"]
        if required_duration is None:
            required_duration = STUDY_DURATION

        reward = get_study_reward(required_duration)
        if reward is None:
            return False

        if elapsed < required_duration:
            return False

        cursor = conn.execute("""
            UPDATE study_sessions
            SET
                completed = 1,
                completed_at = ?,
                duration_seconds = ?,
                earned_coins = ?
            WHERE id = ? AND completed = 0
        """, (
            current_time,
            required_duration,
            reward,
            session["id"]
        ))

        if cursor.rowcount == 1:
            conn.execute("""
                UPDATE pets
                SET coins = coins + ?
                WHERE id = 1
            """, (reward,))

            conn.commit()
            return True

        conn.rollback()
        return False

    finally:
        conn.close()


# Get today's completed study sessions
def get_today_progress():

    # Find the start and end of today in local time
    now = datetime.now().astimezone()

    start_of_day = now.replace(
        hour=0, minute=0, second=0, microsecond=0
    )

    end_of_day = (now + timedelta(days=1)).replace(
        hour=0, minute=0, second=0, microsecond=0
    )

    conn = get_connection()

    try:
        rows = conn.execute("""
            SELECT
                duration_seconds,
                earned_coins
            FROM study_sessions
            WHERE completed = 1
              AND completed_at >= ?
              AND completed_at < ?
        """, (
            int(start_of_day.timestamp()),
            int(end_of_day.timestamp())
        )).fetchall()

        sessions = len(rows)
        seconds = 0
        coins_earned = 0

        for row in rows:
            duration = row["duration_seconds"]
            if duration is None:
                duration = STUDY_DURATION

            seconds += duration

            earned = row["earned_coins"]
            if earned is None:
                earned = get_study_reward(duration)
                if earned is None:
                    earned = STUDY_REWARD

            coins_earned += earned

        minutes = round(seconds / 60, 1)
        if minutes.is_integer():
            minutes = int(minutes)

        return {
            "sessions": sessions,
            "minutes": minutes,
            "coins_earned": coins_earned
        }

    finally:
        conn.close()


# Display the Study Buddy page
@pet_bp.route("/pet")
def pet_page():
    pet = get_pet()
    session = get_active_session()
    progress = get_today_progress()

    # Check for the one-time "just fed" cookie set by the feed route
    just_fed = request.cookies.get("just_fed") == "1"

    active_duration = STUDY_DURATION
    if session and session.get("duration_seconds"):
        active_duration = session["duration_seconds"]

    response = make_response(render_template(
        "pet.html",
        pet=pet,
        session=session,
        study_duration=active_duration,
        study_options=STUDY_OPTIONS,
        just_fed=just_fed,
        progress=progress
    ))

    # Delete the cookie so refreshing the page will not replay the reaction
    if just_fed:
        response.delete_cookie("just_fed")

    return response


# Feed Mochi when the user clicks the button
@pet_bp.route("/pet/feed", methods=["POST"])
def feed():
    # feed_pet() returns True only if the database update worked
    fed = feed_pet()

    response = redirect(url_for("pet.pet_page"))

    # Only set the cookie after a successful feeding (it expires in 30 seconds)
    if fed:
        response.set_cookie("just_fed", "1", max_age=30)

    return response


# Start the study timer
@pet_bp.route("/pet/study/start", methods=["POST"])
def start_study():
    duration_seconds = request.form.get(
        "duration",
        STUDY_DURATION,
        type=int
    )

    start_study_session(duration_seconds)

    return redirect(url_for("pet.pet_page"))


# Finish the study session and claim coins
@pet_bp.route("/pet/study/complete", methods=["POST"])
def complete_study():
    complete_study_session()

    return redirect(url_for("pet.pet_page"))