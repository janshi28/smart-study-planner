# Smart Study Planner

A web app for students to manage study tasks, plan the week and follow a daily study schedule.

## Features

- Register, log in and log out. Each user sees their own data.
- Add, edit, complete and delete tasks with priority, duration and deadline
- Dashboard with progress statistics
- Search and filter tasks
- Weekly study plan
- Study schedule: overdue tasks first, then tasks due today, then by priority, deadline and duration (rule-based)
- Study timer
- SMS deadline reminders through Twilio (optional)

## Tech stack

- Frontend: HTML, CSS, JavaScript
- Backend: Python, Flask
- Database: MySQL or MariaDB

## Run locally

1. Clone the project.

   ```bash
   git clone https://github.com/janshi28/smart-study-planner.git
   cd smart-study-planner
   ```

2. Install the packages.

   ```bash
   python -m pip install -r requirements.txt
   ```

3. Start MySQL (for example, from XAMPP).

4. Set up the database.
   - New install: run `database_setup.sql`.
   - Existing single-user database: back it up first, then follow `MULTI_USER_SETUP.md`.

5. Create a `.env` file in the project folder. Never commit this file.

   ```text
   DB_HOST=localhost
   DB_USER=your_database_user
   DB_PASSWORD=your_database_password
   DB_NAME=smart_study_planner
   SECRET_KEY=a_long_random_string
   SESSION_COOKIE_SECURE=false

   # Optional, for SMS reminders
   TWILIO_ACCOUNT_SID=
   TWILIO_AUTH_TOKEN=
   TWILIO_PHONE=
   OWNER_PHONE=
   ```

6. Start the app.

   ```bash
   python app.py
   ```

## Tests

```bash
python -m unittest discover -s tests -v
```

The tests use an in-memory database, so they do not check a real MySQL server.
