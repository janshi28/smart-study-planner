<div align="center">

# 📚 Smart Study Planner

**Plan smarter. Study on time. Never miss a deadline.**
</div>

A web app that helps students organise study tasks, plan their week, follow a daily study schedule and get deadline reminders.

---

## ✨ Features

| Feature | What it does |
|---|---|
| 🔐 **Accounts** | Register and log in; each student sees only their own data |
| ✅ **Tasks** | Add, edit, complete and delete tasks |
| 📊 **Dashboard** | Progress and study suggestions |
| 🔍 **Search** | Search and filter tasks |
| 🗓️ **Weekly Plan** | Plan Monday to Sunday |
| ⏰ **Study Schedule** | Daily schedule with breaks (rule-based, no AI) |
| 🍅 **Study Timer** | Pomodoro and custom timers |
| 📧 **Reminders** | Email one day before and at the deadline |

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Frontend** | HTML, CSS, JavaScript |
| **Backend** | Python, Flask |
| **Database** | MySQL |

---

## 🚀 Run Locally

### 1️⃣ Clone and install

```bash
git clone https://github.com/janshi28/smart-study-planner.git
cd smart-study-planner
python -m pip install -r requirements.txt
```

### 2️⃣ Start the database

Start **MySQL** (for example, from XAMPP).

### 3️⃣ Set up the database

- **New install:** run `database_setup.sql`.
- **Existing database:** back it up, follow `MULTI_USER_SETUP.md`, then run `database_migrations/002_email_reminders.sql`.

### 4️⃣ Configure

Create a `.env` file in the project folder:

```text
DB_HOST=localhost
DB_PORT=3306
DB_USER=your_database_user
DB_PASSWORD=your_database_password
DB_NAME=smart_study_planner
SECRET_KEY=a_long_random_string
SESSION_COOKIE_SECURE=false
ALLOW_REGISTRATION=true
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_sender_email
SMTP_PASSWORD=your_app_password
SMTP_FROM=your_sender_email
```

> ⚠️ **Never commit your `.env` file.**

### 5️⃣ Start the app

```bash
python app.py
```

---
