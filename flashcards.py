
from flask import Blueprint, render_template, request, redirect, url_for, flash
from database import get_connection

# Create Flashcards Blueprint
flashcards_bp = Blueprint("flashcards", __name__)


@flashcards_bp.route("/flashcards")
def flashcards_page():
    """Display all saved flashcards."""

    conn = get_connection()

    cards = conn.execute("""
        SELECT * FROM flashcards
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    return render_template("flashcards.html", cards=cards)


@flashcards_bp.route("/flashcards/add", methods=["POST"])
def add_flashcard():
    """Create and save a new flashcard."""

    question = request.form.get("question", "").strip()
    answer = request.form.get("answer", "").strip()

    if not question or not answer:
        flash("Please enter both a question and an answer.")
        return redirect(url_for("flashcards.flashcards_page"))

    conn = get_connection()

    conn.execute("""
        INSERT INTO flashcards (question, answer)
        VALUES (?, ?)
    """, (question, answer))

    conn.commit()
    conn.close()

    flash("Your flashcard has been created!")

    return redirect(url_for("flashcards.flashcards_page"))


@flashcards_bp.route("/flashcards/delete/<int:card_id>", methods=["POST"])
def delete_flashcard(card_id):
    """Delete a flashcard."""

    conn = get_connection()

    conn.execute("""
        DELETE FROM flashcards
        WHERE id = ?
    """, (card_id,))

    conn.commit()
    conn.close()

    flash("Flashcard deleted!")

    return redirect(url_for("flashcards.flashcards_page"))
