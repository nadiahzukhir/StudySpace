# StudySpace

**A Python-Based Student Productivity Application**

StudySpace is a web-based academic workspace designed to help students organize their courses, notes, study activities, and schedules in one place.

The application is developed using Python, Flask, SQLite, HTML, CSS, and JavaScript as part of the Computer Programming II final project.

## Features

- **Dashboard:** View an overview of courses, tasks, and academic progress.
- **Courses:** Add, view, and delete registered courses.
- **Notes:** Create, edit, and organize notes by course.
- **Flashcards:** Create and review question-and-answer flashcards.
- **GPA Calculator:** Calculate weighted semester GPA using a 4.5 grading scale.
- **Academic Calendar:** Add, edit, and delete events, navigate months, and create custom event categories.
- **Study Buddy:** Study with Mochi, a virtual pet that rewards completed study sessions with coins.

**Tasks:** Task management is currently under development.

## Technologies Used

- Python — main programming language
- Flask — web application framework
- SQLite — database
- HTML — webpage structure
- CSS — styling and responsive design
- JavaScript — interactive interface functionality
- Git and GitHub — version control and collaboration

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/nadiahzukhir/StudySpace.git
cd StudySpace
```

### 2. Create a Python virtual environment

On macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

On Windows:

```powershell
py -m venv .venv
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Run the application

```bash
python app.py
```

The application automatically initializes the SQLite database when it starts.

### 5. Open StudySpace in a browser

After running the application, open a web browser on the **same computer** and visit:

http://127.0.0.1:5001

**Note:** This is a local development address, not a publicly hosted website. Each user must first install and run StudySpace on their own computer by following the instructions above.

Keep the terminal running while using StudySpace.

To stop the application, press `Ctrl + C` in the terminal.

## Database

StudySpace uses SQLite to store application data locally in `studyspace.db`.

The database is automatically initialized on startup. The application creates its required tables if they do not already exist.

Data saved in the database remains available after restarting the application.

## Testing

The project includes automated tests for several features.

Run the GPA Calculator tests:

```bash
python tests/test_gpa.py
```

Run the Calendar tests:

```bash
python tests/test_calendar.py
```

Additional feature testing and manual browser testing are performed to verify the application's functionality.

## Project Information

- Course: Computer Programming II
- Project Type: Group Final Project
- Team Size: 3 members
- Institution: Korea University

## Notes

StudySpace is intended for educational and local demonstration purposes. Online deployment is not required to run the application.

## License

Created as an academic course project.