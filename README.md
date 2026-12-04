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
- **Tasks:** Create, edit, delete, and track assignments with deadlines, priorities, completion statuses, and overdue indicators.

## Technologies Used

- Python — main programming language
- Flask — web application framework
- Jinja2 — template engine for rendering dynamic HTML pages using Python data.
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

StudySpace was tested using both automated testing and manual functional testing.

### Automated Testing

Automated tests were developed using Python's `unittest` framework and executed using `pytest` to verify the application's core functionality.

The tests cover the following modules:

- **Academic Calendar:** 11 tests
- **GPA Calculator:** 22 tests
- **Tasks Management:** 12 tests
- **Study Buddy:** 8 tests

**Total: 53 automated test cases**

To run the automated tests, install pytest:

```bash
python -m pip install pytest
```

Then run all tests from the project root directory:

```bash
python -m pytest tests/ -v
```

**Test Result:** All 53 test cases passed successfully during the final recorded test run.

### Manual Functional Testing

Manual testing was also performed to verify the user interface and functionality of the following features:

- **Dashboard:** Task statistics, completion progress, and upcoming deadlines.
- **Courses:** Adding and viewing registered courses.
- **Notes:** Creating, viewing, and editing course-related notes.
- **Flashcards:** Creating flashcards, flipping cards, and navigating between questions.
- **Navigation:** Accessing different pages and verifying that the interface displays correctly.

Both testing methods were used to evaluate the functionality and reliability of StudySpace.

## Project Information

- Course: Computer Programming II
- Project Type: Group Final Project
- Team Members: 1) Nadiah Nabilah Binti Mohd Akhir
                2) Syafiqah Maisarah Binti Mohd Sallehuddin
                3) Muhammad Afif Najmi Bin Benyazwar
- Institution: Korea University
