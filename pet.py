
import time
from flask import Blueprint, render_template, redirect, url_for, request, make_response
from database import get_connection
from datetime import datetime, timedelta

# Create a blueprint for Study Buddy
pet_bp = Blueprint("pet", __name__)

# Study duration is 25 minutes, reward is 10 coins
STUDY_DURATION = 25 * 60
STUDY_REWARD = 10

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
def start_study_session():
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

        
        # Save the start time and required duration
        conn.execute("""
            INSERT INTO study_sessions (started_at, duration_seconds)
            VALUES (?, ?)
        """, (int(time.time()), STUDY_DURATION))


        conn.commit()
        return True

    finally:
        conn.close()


# Complete studying and earn coins
def complete_study_session():
    conn = get_connection()

    try:
        # Find the unfinished study session
        session = conn.execute("""
            SELECT * FROM study_sessions
            WHERE completed = 0
            ORDER BY id DESC
            LIMIT 1
        """).fetchone()

        if not session:
            return False

        
        # Check the time passed since studying started
        current_time = int(time.time())
        elapsed = current_time - session["started_at"]

        # Use the duration saved when the session started
        required_duration = session["duration_seconds"]

        # Older unfinished sessions might not have a duration
        if required_duration is None:
            required_duration = STUDY_DURATION

        if elapsed < required_duration:
            return False


        
        # Mark the session completed and save the finish time
        cursor = conn.execute("""
            UPDATE study_sessions
            SET completed = 1, completed_at = ?
            WHERE id = ? AND completed = 0
        """, (current_time, session["id"]))


        # Give 10 coins only if the session was just completed
        if cursor.rowcount == 1:
            conn.execute("""
                UPDATE pets
                SET coins = coins + ?
                WHERE id = 1
            """, (STUDY_REWARD,))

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
        # Count sessions completed today
        result = conn.execute("""
            SELECT
                COUNT(*) AS total_sessions,
                COALESCE(SUM(duration_seconds), 0) AS total_seconds
            FROM study_sessions
            WHERE completed = 1
              AND completed_at >= ?
              AND completed_at < ?
        """, (
            int(start_of_day.timestamp()),
            int(end_of_day.timestamp())
        )).fetchone()

        sessions = result["total_sessions"]
        seconds = result["total_seconds"]

        # Convert study time into minutes
        minutes = round(seconds / 60, 1)
        if minutes.is_integer():
            minutes = int(minutes)

        # Each completed session earns 10 coins
        coins_earned = sessions * STUDY_REWARD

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

    response = make_response(render_template(
        "pet.html",
        pet=pet,
        session=session,
        study_duration=STUDY_DURATION,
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
    start_study_session()

    return redirect(url_for("pet.pet_page"))


# Finish the study session and claim coins
@pet_bp.route("/pet/study/complete", methods=["POST"])
def complete_study():
    complete_study_session()

    return redirect(url_for("pet.pet_page"))