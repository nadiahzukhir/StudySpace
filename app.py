
from flask import Flask
from database import init_db, init_pet

# Import the feature Blueprints
from dashboard import dashboard_bp
from courses import courses_bp
from notes import notes_bp
from tasks import tasks_bp
from flashcards import flashcards_bp
from pet import pet_bp
from gpa import gpa_bp
from calendar_routes import calendar_bp

# Create Flask application
app = Flask(__name__)

app.config["SECRET_KEY"] = "studyspace-development-key"

# Initialize database
with app.app_context():
    init_db()
    init_pet()

# Connect all features to the main application
app.register_blueprint(dashboard_bp)
app.register_blueprint(courses_bp)
app.register_blueprint(notes_bp)
app.register_blueprint(tasks_bp)
app.register_blueprint(flashcards_bp)

app.register_blueprint(pet_bp)
app.register_blueprint(gpa_bp)
app.register_blueprint(calendar_bp)
if __name__ == "__main__":
    app.run(debug=True, port=5001)
