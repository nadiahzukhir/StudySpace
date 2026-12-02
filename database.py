import sqlite3
from pathlib import Path

# Store the database file inside the StudySpace folder
DB_PATH = Path(__file__).resolve().parent / "studyspace.db"


def get_connection():
    """Create a connection to the SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create the database tables if they don't exist."""
    conn = get_connection()

    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS courses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                code TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                course_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL DEFAULT '',
                FOREIGN KEY (course_id)
                    REFERENCES courses(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                course_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                deadline TEXT NOT NULL,
                priority TEXT NOT NULL DEFAULT 'Medium',
                status TEXT NOT NULL DEFAULT 'Pending',
                FOREIGN KEY (course_id)
                    REFERENCES courses(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS flashcards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            
            
            CREATE TABLE IF NOT EXISTS pets (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL DEFAULT 'Mochi',
                coins INTEGER NOT NULL DEFAULT 0,
                happiness INTEGER NOT NULL DEFAULT 50,
                room_theme TEXT NOT NULL DEFAULT 'lavender'
            );
            
            
            -- Store study sessions and completion details
            CREATE TABLE IF NOT EXISTS study_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                started_at INTEGER NOT NULL,
                completed INTEGER NOT NULL DEFAULT 0,
                completed_at INTEGER,
                duration_seconds INTEGER
            );

            CREATE TABLE IF NOT EXISTS event_categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            );

            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                event_date TEXT NOT NULL,
                event_time TEXT,
                category_id INTEGER NOT NULL,
                FOREIGN KEY (category_id)
                    REFERENCES event_categories(id)
            );

        """)

        conn.executemany(
            "INSERT OR IGNORE INTO event_categories (name) VALUES (?)",
            [("Study",), ("Deadline",), ("Personal",)]
        )

        # Check which columns already exist
        columns = [
            row["name"]
            for row in conn.execute("PRAGMA table_info(study_sessions)")
        ]

        # Add completion time to existing databases
        if "completed_at" not in columns:
            conn.execute("""
                ALTER TABLE study_sessions
                ADD COLUMN completed_at INTEGER
            """)

        # Save the duration of each study session
        if "duration_seconds" not in columns:
            conn.execute("""
                ALTER TABLE study_sessions
                ADD COLUMN duration_seconds INTEGER
            """)

        # Add the reward earned by each completed study session
        if "earned_coins" not in columns:
            conn.execute("""
                ALTER TABLE study_sessions
                ADD COLUMN earned_coins INTEGER
            """)

            # Older completed sessions earned the fixed 25-minute reward
            conn.execute("""
                UPDATE study_sessions
                SET earned_coins = 10
                WHERE completed = 1 AND earned_coins IS NULL
            """)

        conn.commit()
        print("StudySpace database initialized successfully!")

    finally:
        conn.close()


# Create a default cat if there isn't one yet
def init_pet():
    conn = get_connection()

    try:
        conn.execute("""
            INSERT OR IGNORE INTO pets (id, name, coins, happiness, room_theme)
            VALUES (1, 'Mochi', 0, 50, 'lavender')
        """)

        conn.commit()

    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    init_pet()
