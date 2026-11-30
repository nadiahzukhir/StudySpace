
import sys
import tempfile
from pathlib import Path

# Allow the test to import files from the project folder
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import database
import pet
from app import app


def test_study_progress():

    # Use a temporary database instead of the real one
    with tempfile.TemporaryDirectory() as folder:
        original_db = database.DB_PATH
        original_duration = pet.STUDY_DURATION

        try:
            database.DB_PATH = Path(folder) / "test_studyspace.db"

            # Create tables and Mochi in the test database
            database.init_db()
            database.init_pet()

            # Use 10 seconds for testing
            pet.STUDY_DURATION = 10

            client = app.test_client()

            # Start a study session
            response = client.post("/pet/study/start")
            assert response.status_code == 302

            # Simulate that 11 seconds have passed
            conn = database.get_connection()

            try:
                conn.execute("""
                    UPDATE study_sessions
                    SET started_at = started_at - 11
                    WHERE completed = 0
                """)

                conn.commit()

            finally:
                conn.close()

            # Complete the study session
            response = client.post("/pet/study/complete")
            assert response.status_code == 302

            # Check today's progress
            progress = pet.get_today_progress()

            assert progress["sessions"] == 1
            assert progress["minutes"] == 0.2
            assert progress["coins_earned"] == 10

            # Check Mochi received the coins
            mochi = pet.get_pet()
            assert mochi["coins"] == 10

            # Try claiming the same session again
            client.post("/pet/study/complete")

            # Coins must still be 10
            mochi = pet.get_pet()
            assert mochi["coins"] == 10

            print("All Study Buddy progress tests passed!")

        finally:
            # Restore the original settings
            database.DB_PATH = original_db
            pet.STUDY_DURATION = original_duration


if __name__ == "__main__":
    test_study_progress()
