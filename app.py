from flask import Flask, request, jsonify, send_from_directory, abort, session, redirect, url_for
import mysql.connector
from mysql.connector import Error
import os
import threading
import time
import secrets
import hmac
import re
import smtplib
from email.message import EmailMessage
from datetime import datetime, date, timedelta, time as dt_time
from twilio.rest import Client
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash
import click

# Get the directory where this script is located
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

app = Flask(__name__, static_folder=None)
app.config.update(
    SECRET_KEY=os.getenv("SECRET_KEY"),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("SESSION_COOKIE_SECURE", "true").lower() == "true",
    PERMANENT_SESSION_LIFETIME=timedelta(hours=12),
)
ALLOW_REGISTRATION = os.getenv("ALLOW_REGISTRATION", "false").lower() == "true"
PROTECTED_API_ENDPOINTS = {
    "get_tasks",
    "add_task",
    "mark_done",
    "update_task",
    "delete_task",
    "get_weekly_plan",
    "save_weekly_plan",
    "auth_logout",
}

# =========================
# SERVE STATIC FILES
# =========================
PUBLIC_FILES = {
    "index.html",
    "task.html",
    "all-tasks.html",
    "search.html",
    "study-timer.html",
    "weekly-plan.html",
    "study-schedule.html",
    "auth.html",
    "register.html",
    "style.css",
    "script.js",
    "auth.js",
    "scheduler.js",
    "alarm.mp3",
}

@app.route("/")
def serve_index():
    if not session.get("user_id"):
        return redirect(url_for("serve_static", filename="auth.html"))
    return send_from_directory(BASE_DIR, "index.html")

@app.route("/<path:filename>")
def serve_static(filename):
    if filename not in PUBLIC_FILES:
        abort(404)
    return send_from_directory(BASE_DIR, filename)

@app.before_request
def enforce_authentication_and_csrf():
    if (
        request.endpoint == "serve_index"
        or request.endpoint in PROTECTED_API_ENDPOINTS
        or (request.endpoint and request.endpoint.startswith("auth_"))
    ) and not app.secret_key:
        return jsonify({"error": "Set SECRET_KEY in the server environment before using accounts"}), 503

    if request.endpoint in PROTECTED_API_ENDPOINTS and not session.get("user_id"):
        return jsonify({"error": "Login required"}), 401

    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        session_token = session.get("csrf_token")
        request_token = request.headers.get("X-CSRF-Token", "")
        if not session_token or not request_token or not hmac.compare_digest(session_token, request_token):
            return jsonify({"error": "Invalid or missing CSRF token"}), 403

    return None

@app.after_request
def prevent_private_response_caching(response):
    if (
        request.endpoint in PROTECTED_API_ENDPOINTS
        or (request.endpoint and request.endpoint.startswith("auth_"))
    ):
        response.headers["Cache-Control"] = "no-store"
    return response

# =========================
# TWILIO CONFIG
# =========================
account_sid = os.getenv("TWILIO_ACCOUNT_SID", "").strip()
auth_token = os.getenv("TWILIO_AUTH_TOKEN", "").strip()
twilio_number = os.getenv("TWILIO_PHONE", "").strip()

# =========================
# DATABASE CONNECTION
# =========================
def get_db_connection():
    try:
        db_port_raw = os.getenv("DB_PORT", "3306").strip()
        db_port = int(db_port_raw) if db_port_raw else 3306
        return mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=db_port,
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", ""),
            database=os.getenv("DB_NAME", "smart_study_planner")
        )
    except (Error, ValueError) as e:
        print("❌ DB error:", e)
        return None

def require_secret_key():
    if not app.secret_key:
        return jsonify({"error": "Set SECRET_KEY in the server environment before using accounts"}), 503
    return None

@app.route("/auth/csrf", methods=["GET"])
def auth_csrf():
    config_error = require_secret_key()
    if config_error:
        return config_error
    if not session.get("csrf_token"):
        session["csrf_token"] = secrets.token_urlsafe(32)
    return jsonify({"csrf_token": session["csrf_token"]})

@app.route("/auth/me", methods=["GET"])
def auth_me():
    user_id = session.get("user_id")
    if not user_id:
        return jsonify({"authenticated": False, "registration_enabled": ALLOW_REGISTRATION})

    db = get_db_connection()
    if not db:
        return jsonify({"error": "Database connection failed"}), 500
    try:
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT id, email FROM users WHERE id=%s", (user_id,))
        user = cursor.fetchone()
        cursor.close()
        if not user:
            session.clear()
            return jsonify({"authenticated": False, "registration_enabled": ALLOW_REGISTRATION})
        return jsonify({
            "authenticated": True,
            "email": user["email"],
            "registration_enabled": ALLOW_REGISTRATION,
        })
    except Exception as e:
        print(f"❌ Error checking session: {e}")
        return jsonify({"error": "Could not verify login"}), 500
    finally:
        if db and db.is_connected():
            db.close()

@app.route("/auth/register", methods=["POST"])
def auth_register():
    config_error = require_secret_key()
    if config_error:
        return config_error
    if not ALLOW_REGISTRATION:
        return jsonify({"error": "Registration is disabled by the server"}), 403

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Request body must be a JSON object"}), 400
    email = data.get("email")
    password = data.get("password")
    if not isinstance(email, str) or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email.strip()):
        return jsonify({"error": "Enter a valid email address"}), 400
    email = email.strip().lower()
    if len(email) > 254:
        return jsonify({"error": "Email address is too long"}), 400
    if not isinstance(password, str) or len(password) < 12:
        return jsonify({"error": "Password must be at least 12 characters"}), 400

    db = get_db_connection()
    if not db:
        return jsonify({"error": "Database connection failed"}), 500
    try:
        cursor = db.cursor()
        cursor.execute("SELECT COUNT(*) FROM users")
        if cursor.fetchone()[0] == 0:
            cursor.close()
            return jsonify({"error": "Create the first account with the server's create-first-user command"}), 409
        cursor.execute("SELECT COUNT(*) FROM tasks WHERE user_id IS NULL")
        unassigned_tasks = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM weekly_plans WHERE user_id IS NULL")
        unassigned_plans = cursor.fetchone()[0]
        if unassigned_tasks or unassigned_plans:
            cursor.close()
            return jsonify({"error": "Finish assigning existing data to the first account before registration"}), 409
        cursor.execute(
            "INSERT INTO users (email, password_hash) VALUES (%s, %s)",
            (email, generate_password_hash(password))
        )
        user_id = cursor.lastrowid
        db.commit()
        cursor.close()
        session.clear()
        session.permanent = True
        session["user_id"] = user_id
        session["csrf_token"] = secrets.token_urlsafe(32)
        return jsonify({"message": "Account created", "email": email})
    except Error as e:
        if db.is_connected():
            db.rollback()
        if getattr(e, "errno", None) == 1062:
            return jsonify({"error": "An account with that email already exists"}), 409
        print(f"❌ Registration failed: {e}")
        return jsonify({"error": "Could not create account"}), 500
    finally:
        if db and db.is_connected():
            db.close()

@app.route("/auth/login", methods=["POST"])
def auth_login():
    config_error = require_secret_key()
    if config_error:
        return config_error
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Request body must be a JSON object"}), 400
    email = data.get("email")
    password = data.get("password")
    if not isinstance(email, str) or not isinstance(password, str):
        return jsonify({"error": "Email and password are required"}), 400

    db = get_db_connection()
    if not db:
        return jsonify({"error": "Database connection failed"}), 500
    try:
        cursor = db.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, email, password_hash FROM users WHERE email=%s",
            (email.strip().lower(),)
        )
        user = cursor.fetchone()
        cursor.close()
        if not user or not check_password_hash(user["password_hash"], password):
            return jsonify({"error": "Email or password is incorrect"}), 401
        session.clear()
        session.permanent = True
        session["user_id"] = user["id"]
        session["csrf_token"] = secrets.token_urlsafe(32)
        return jsonify({"message": "Logged in", "email": user["email"]})
    except Exception as e:
        print(f"❌ Login failed: {e}")
        return jsonify({"error": "Could not log in"}), 500
    finally:
        if db and db.is_connected():
            db.close()

@app.route("/auth/logout", methods=["POST"])
def auth_logout():
    session.clear()
    return jsonify({"message": "Logged out"})

@app.cli.command("create-first-user")
def create_first_user():
    """Create the initial owner and attach legacy tasks and plans to it."""
    email = click.prompt("Owner email").strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) or len(email) > 254:
        raise click.ClickException("Enter a valid email address")
    password = click.prompt("Password (at least 12 characters)", hide_input=True, confirmation_prompt=True)
    if len(password) < 12:
        raise click.ClickException("Password must be at least 12 characters")

    db = get_db_connection()
    if not db:
        raise click.ClickException("Database connection failed")
    try:
        cursor = db.cursor()
        cursor.execute("SELECT COUNT(*) FROM users")
        if cursor.fetchone()[0] != 0:
            raise click.ClickException("The first account already exists")
        cursor.execute(
            "INSERT INTO users (email, password_hash) VALUES (%s, %s)",
            (email, generate_password_hash(password))
        )
        owner_id = cursor.lastrowid
        cursor.execute("UPDATE tasks SET user_id=%s WHERE user_id IS NULL", (owner_id,))
        task_count = cursor.rowcount
        cursor.execute("UPDATE weekly_plans SET user_id=%s WHERE user_id IS NULL", (owner_id,))
        plan_count = cursor.rowcount
        db.commit()
        click.echo(f"Created first account. Assigned {task_count} tasks and {plan_count} weekly plans.")
    except click.ClickException:
        if db.is_connected():
            db.rollback()
        raise
    except Exception as e:
        if db.is_connected():
            db.rollback()
        raise click.ClickException(f"Could not create the first account: {e}") from e
    finally:
        if db and db.is_connected():
            db.close()

@app.cli.command("finalize-user-ownership")
def finalize_user_ownership():
    """Require ownership on all existing task and weekly-plan rows."""
    db = get_db_connection()
    if not db:
        raise click.ClickException("Database connection failed")
    try:
        cursor = db.cursor()
        cursor.execute("SELECT COUNT(*) FROM users")
        if cursor.fetchone()[0] != 1:
            raise click.ClickException("Run this after creating exactly the first account and before enabling registration")
        cursor.execute("SELECT COUNT(*) FROM tasks WHERE user_id IS NULL")
        unassigned_tasks = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM weekly_plans WHERE user_id IS NULL")
        unassigned_plans = cursor.fetchone()[0]
        if unassigned_tasks or unassigned_plans:
            raise click.ClickException(
                f"Ownership backfill incomplete: {unassigned_tasks} tasks and {unassigned_plans} plans remain unassigned"
            )
        cursor.execute("ALTER TABLE tasks MODIFY user_id INT NOT NULL")
        cursor.execute("ALTER TABLE weekly_plans MODIFY user_id INT NOT NULL")
        cursor.close()
        click.echo("Task and weekly-plan ownership is now required.")
    except click.ClickException:
        raise
    except Exception as e:
        raise click.ClickException(f"Could not finalize ownership: {e}") from e
    finally:
        if db and db.is_connected():
            db.close()

# =========================
# SEND EMAIL & SMS
# =========================
EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
MAX_EXTRA_EMAILS = 10

def parse_extra_emails(raw_value):
    if raw_value is None:
        return "", None
    if not isinstance(raw_value, str):
        return "", "extra_emails must be a string"
    cleaned_raw = raw_value.strip()
    if not cleaned_raw:
        return "", None

    parts = [p.strip().lower() for p in re.split(r"[,;\n]+", cleaned_raw) if p.strip()]
    unique_emails = []
    seen = set()
    for email in parts:
        if len(email) > 254 or not EMAIL_PATTERN.fullmatch(email):
            return "", f"Invalid email address: {email}"
        if email not in seen:
            seen.add(email)
            unique_emails.append(email)

    if len(unique_emails) > MAX_EXTRA_EMAILS:
        return "", f"You can add at most {MAX_EXTRA_EMAILS} extra alert emails"

    return ", ".join(unique_emails), None

def build_reminder_recipients(owner_email, extra_emails_str):
    recipients = []
    seen = set()
    candidates = [owner_email]
    if extra_emails_str:
        candidates.extend(re.split(r"[,;\n]+", extra_emails_str))
    for item in candidates:
        email = (item or "").strip().lower()
        if email and EMAIL_PATTERN.fullmatch(email) and email not in seen:
            seen.add(email)
            recipients.append(email)
    return recipients

def send_email(recipients, subject, body):
    smtp_host = os.getenv("SMTP_HOST", "").strip()
    smtp_port_raw = os.getenv("SMTP_PORT", "587").strip()
    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_password = os.getenv("SMTP_PASSWORD", "").strip()
    smtp_from = os.getenv("SMTP_FROM", "").strip() or smtp_user

    clean_recipients = [r.strip() for r in (recipients or []) if r and r.strip()]
    if not clean_recipients:
        print("⚠️ Email skipped: missing recipient email")
        return False
    if not smtp_host or not smtp_user or not smtp_password:
        print("⚠️ Email skipped: SMTP environment variables are not fully configured")
        return False

    try:
        smtp_port = int(smtp_port_raw) if smtp_port_raw else 587
    except ValueError:
        print("❌ Email failed: SMTP_PORT must be a number")
        return False

    msg = EmailMessage()
    msg["From"] = smtp_from
    msg["To"] = clean_recipients[0]
    if len(clean_recipients) > 1:
        msg["Bcc"] = ", ".join(clean_recipients[1:])
    msg["Subject"] = subject
    msg.set_content(body)

    try:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=15) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(smtp_user, smtp_password)
            server.send_message(msg)
        print(f"✅ Email sent to {len(clean_recipients)} recipient(s): {subject}")
        return True
    except Exception as e:
        print("❌ Email failed:", e)
        return False

def send_sms(to_number, message):
    try:
        recipient = (to_number or "").strip()
        if not recipient:
            return False
        if not account_sid or not auth_token or not twilio_number:
            print("⚠️ SMS skipped: Twilio environment variables are not fully configured")
            return False
        client = Client(account_sid, auth_token)
        client.messages.create(
            body=message,
            from_=twilio_number,
            to=recipient
        )
        print(f"✅ SMS sent to {recipient}")
        return True
    except Exception as e:
        print("❌ SMS failed:", e)
        return False

def validate_task_payload(data, require_all=False):
    if not isinstance(data, dict):
        return "Request body must be a JSON object"

    required = ("name", "subject", "priority", "deadline_date", "deadline_time")
    if require_all:
        for field in required:
            if field not in data or data[field] in (None, ""):
                return f"{field} is required"

    for field in ("name", "subject"):
        if field in data and (not isinstance(data[field], str) or not data[field].strip()):
            return f"{field} is required"

    if "priority" in data:
        try:
            if int(data["priority"]) not in (1, 2, 3):
                return "priority must be 1, 2, or 3"
        except (TypeError, ValueError):
            return "priority must be 1, 2, or 3"

    if "duration" in data:
        try:
            duration = float(data["duration"])
        except (TypeError, ValueError):
            return "duration must be a number"
        if duration < 0.25:
            return "duration must be at least 0.25 hours"

    if "status" in data and data["status"] not in ("todo", "in_progress", "completed"):
        return "status must be todo, in_progress, or completed"

    if "phone_number" in data and data["phone_number"] is not None and not isinstance(data["phone_number"], str):
        return "phone_number must be a string"

    if "extra_emails" in data:
        _, extra_err = parse_extra_emails(data.get("extra_emails"))
        if extra_err:
            return extra_err

    if "deadline_date" in data:
        try:
            datetime.strptime(str(data["deadline_date"]), "%Y-%m-%d")
        except (TypeError, ValueError):
            return "deadline_date must use YYYY-MM-DD"

    if "deadline_time" in data:
        try:
            datetime.strptime(str(data["deadline_time"]), "%H:%M")
        except (TypeError, ValueError):
            return "deadline_time must use HH:MM"

    return None

# =========================
# DEADLINE REMINDERS (EMAIL + OPTIONAL SMS)
# =========================
REMINDER_WINDOW_SECONDS = 900  # 15 minutes past target time

def normalize_time_to_hhmm(deadline_time):
    if isinstance(deadline_time, timedelta):
        total_minutes = int(deadline_time.total_seconds() // 60)
        return f"{total_minutes // 60:02}:{total_minutes % 60:02}"
    if isinstance(deadline_time, dt_time):
        return deadline_time.strftime("%H:%M")
    if isinstance(deadline_time, str) and deadline_time.strip():
        cleaned = deadline_time.strip()
        time_format = "%H:%M" if len(cleaned) == 5 else "%H:%M:%S"
        return datetime.strptime(cleaned, time_format).strftime("%H:%M")
    return ""

def parse_deadline_datetime(deadline_date_val, deadline_time_val):
    if not deadline_date_val or not deadline_time_val:
        return None
    if isinstance(deadline_date_val, datetime):
        d = deadline_date_val.date()
    elif isinstance(deadline_date_val, date):
        d = deadline_date_val
    else:
        try:
            d = datetime.strptime(str(deadline_date_val), "%Y-%m-%d").date()
        except ValueError:
            return None

    if isinstance(deadline_time_val, timedelta):
        total_seconds = int(deadline_time_val.total_seconds())
        t = dt_time(
            (total_seconds // 3600) % 24,
            (total_seconds % 3600) // 60,
            total_seconds % 60
        )
    elif isinstance(deadline_time_val, dt_time):
        t = deadline_time_val
    else:
        hhmm = normalize_time_to_hhmm(deadline_time_val)
        if not hhmm:
            return None
        t = datetime.strptime(hhmm, "%H:%M").time()

    return datetime.combine(d, t)

def format_priority_label(priority):
    try:
        p = int(priority)
    except (TypeError, ValueError):
        return "Medium"
    if p == 1:
        return "High"
    if p == 3:
        return "Low"
    return "Medium"

def format_reminder_email_body(task, kind_label):
    deadline_str = task.get("deadline_date")
    if isinstance(deadline_str, (datetime, date)):
        deadline_str = deadline_str.strftime("%Y-%m-%d")
    time_str = normalize_time_to_hhmm(task.get("deadline_time")) or "N/A"
    lines = [
        f"Hi,",
        "",
        f"This is your Smart Study Planner reminder ({kind_label}):",
        "",
        f"Task: {task.get('name', 'Untitled task')}",
        f"Subject: {task.get('subject') or 'General'}",
        f"Priority: {format_priority_label(task.get('priority'))}",
        f"Deadline: {deadline_str} at {time_str}",
        f"Estimated duration: {task.get('duration') or 0} hour(s)",
    ]
    notes = (task.get("notes") or "").strip()
    if notes:
        lines.append(f"Notes: {notes}")
    lines.extend(["", "Stay focused — you've got this!", "— Smart Study Planner"])
    return "\n".join(lines)

def process_due_reminders(now=None):
    current_time = now or datetime.now()
    today = current_time.strftime("%Y-%m-%d")
    tomorrow = (current_time.date() + timedelta(days=1)).strftime("%Y-%m-%d")
    sent_count = 0

    db = get_db_connection()
    if not db:
        return 0

    try:
        cursor = db.cursor(dictionary=True)
        cursor.execute("""
            SELECT t.*, u.email AS owner_email
            FROM tasks t
            JOIN users u ON u.id = t.user_id
            WHERE t.deadline_date IN (%s, %s)
            AND t.user_id IS NOT NULL
            AND t.status != 'completed'
            AND (
                t.reminder_sent IS NULL OR t.reminder_sent = 0
                OR t.day_before_reminder_sent IS NULL OR t.day_before_reminder_sent = 0
            )
        """, (today, tomorrow))

        tasks = cursor.fetchall()

        for task in tasks:
            deadline_dt = parse_deadline_datetime(task.get("deadline_date"), task.get("deadline_time"))
            if not deadline_dt:
                continue

            recipients = build_reminder_recipients(
                task.get("owner_email"),
                task.get("extra_emails")
            )

            # 1) Day-before reminder (24 hours before deadline)
            day_before_sent = int(task.get("day_before_reminder_sent") or 0) == 1
            if not day_before_sent:
                day_before_dt = deadline_dt - timedelta(days=1)
                diff_day_before = (current_time - day_before_dt).total_seconds()
                if 0 <= diff_day_before <= REMINDER_WINDOW_SECONDS:
                    subject = f"⏰ Tomorrow's deadline: {task.get('name', 'Study task')}"
                    body = format_reminder_email_body(task, "due tomorrow")
                    if send_email(recipients, subject, body):
                        cursor.execute(
                            "UPDATE tasks SET day_before_reminder_sent = 1 WHERE id=%s AND user_id=%s",
                            (task["id"], task["user_id"])
                        )
                        db.commit()
                        sent_count += 1

            # 2) At-deadline reminder
            deadline_sent = int(task.get("reminder_sent") or 0) == 1
            if not deadline_sent:
                diff_deadline = (current_time - deadline_dt).total_seconds()
                if 0 <= diff_deadline <= REMINDER_WINDOW_SECONDS:
                    subject = f"🚨 Deadline now: {task.get('name', 'Study task')}"
                    body = format_reminder_email_body(task, "deadline now")
                    email_ok = send_email(recipients, subject, body)

                    phone = (task.get("phone_number") or "").strip()
                    sms_ok = False
                    if phone and account_sid and auth_token and twilio_number:
                        sms_ok = send_sms(phone, f"📚 Reminder: {task['name']} deadline now!")

                    if email_ok or sms_ok:
                        cursor.execute(
                            "UPDATE tasks SET reminder_sent = 1 WHERE id=%s AND user_id=%s",
                            (task["id"], task["user_id"])
                        )
                        db.commit()
                        sent_count += 1

        cursor.close()
    except Exception as e:
        print("❌ Scheduler error:", e)
    finally:
        if db and db.is_connected():
            db.close()

    return sent_count

def deadline_sms_scheduler():
    print("⏰ Deadline reminder scheduler started (email + optional SMS)...")

    while True:
        process_due_reminders()
        time.sleep(30)

@app.cli.command("run-reminders")
@click.option("--once", is_flag=True, help="Check due reminders once and exit.")
def run_reminders_command(once):
    """Run the deadline reminder worker (use separately from Gunicorn in production)."""
    if once:
        sent = process_due_reminders()
        click.echo(f"Processed due reminders. Sent: {sent}")
    else:
        deadline_sms_scheduler()

# =========================
# TASK ROUTES
# =========================
@app.route("/tasks", methods=["GET"])
def get_tasks():
    db = get_db_connection()
    if not db:
        return jsonify({"error": "Database connection failed"}), 500
    
    try:
        cursor = db.cursor(dictionary=True)
        cursor.execute(
            "SELECT * FROM tasks WHERE user_id=%s ORDER BY created_at DESC",
            (session["user_id"],)
        )
        tasks = cursor.fetchall()

        for task in tasks:
            deadline_date = task.get("deadline_date")
            if isinstance(deadline_date, (datetime, date)):
                task["deadline_date"] = deadline_date.strftime("%Y-%m-%d")

            deadline_time = task.get("deadline_time")
            if isinstance(deadline_time, timedelta):
                total_minutes = int(deadline_time.total_seconds() // 60)
                task["deadline_time"] = f"{total_minutes // 60:02}:{total_minutes % 60:02}"
            elif isinstance(deadline_time, dt_time):
                task["deadline_time"] = deadline_time.strftime("%H:%M")
            elif isinstance(deadline_time, str):
                time_format = "%H:%M" if len(deadline_time) == 5 else "%H:%M:%S"
                task["deadline_time"] = datetime.strptime(deadline_time, time_format).strftime("%H:%M")

        cursor.close()
        return jsonify(tasks)
    except Exception as e:
        print(f"❌ Error fetching tasks: {e}")
        return jsonify({"error": "Failed to load tasks"}), 500
    finally:
        if db and db.is_connected():
            db.close()

@app.route("/add-task", methods=["POST"])
def add_task():
    data = request.get_json(silent=True)
    error = validate_task_payload(data, require_all=True)
    if error:
        return jsonify({"error": error}), 400

    db = get_db_connection()
    if not db:
        return jsonify({"error": "Database connection failed"}), 500
    
    try:
        cursor = db.cursor()
        extra_emails, _ = parse_extra_emails(data.get("extra_emails"))
        phone_number = (data.get("phone_number") or "").strip()

        cursor.execute("""
            INSERT INTO tasks
            (user_id, name, subject, priority, duration, deadline_date, deadline_time, notes, status, phone_number, extra_emails, reminder_sent, day_before_reminder_sent)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,0,0)
        """, (
            session["user_id"],
            data.get("name"),
            data.get("subject"),
            data.get("priority"),
            data.get("duration"),
            data.get("deadline_date"),
            data.get("deadline_time"),
            data.get("notes"),
            data.get("status", "todo"),
            phone_number,
            extra_emails
        ))

        db.commit()
        cursor.close()

        return jsonify({"message": "Task added"})
    except Exception as e:
        print(f"❌ Error adding task: {e}")
        return jsonify({"error": "Failed to add task"}), 500
    finally:
        if db and db.is_connected():
            db.close()

@app.route("/mark-done/<int:task_id>", methods=["PUT"])
def mark_done(task_id):
    db = get_db_connection()
    if not db:
        return jsonify({"error": "Database connection failed"}), 500
    
    try:
        cursor = db.cursor()
        cursor.execute(
            "UPDATE tasks SET status='completed' WHERE id=%s AND user_id=%s",
            (task_id, session["user_id"])
        )
        if cursor.rowcount == 0:
            cursor.execute(
                "SELECT id FROM tasks WHERE id=%s AND user_id=%s",
                (task_id, session["user_id"])
            )
            if not cursor.fetchone():
                cursor.close()
                return jsonify({"error": "Task not found"}), 404
        db.commit()
        cursor.close()
        return jsonify({"message": "Task marked done"})
    except Exception as e:
        print(f"❌ Error marking task done: {e}")
        return jsonify({"error": "Failed to update task"}), 500
    finally:
        if db and db.is_connected():
            db.close()

@app.route("/update-task/<int:task_id>", methods=["PUT"])
def update_task(task_id):
    data = request.get_json(silent=True)
    error = validate_task_payload(data, require_all=True)
    if error:
        return jsonify({"error": error}), 400

    db = get_db_connection()
    if not db:
        return jsonify({"error": "Database connection failed"}), 500
    
    try:
        cursor = db.cursor(dictionary=True)
        cursor.execute(
            "SELECT deadline_date, deadline_time FROM tasks WHERE id=%s AND user_id=%s",
            (task_id, session["user_id"])
        )
        existing = cursor.fetchone()
        if not existing:
            cursor.close()
            return jsonify({"error": "Task not found"}), 404

        existing_date = existing.get("deadline_date")
        if isinstance(existing_date, (datetime, date)):
            existing_date = existing_date.strftime("%Y-%m-%d")
        existing_time = normalize_time_to_hhmm(existing.get("deadline_time"))
        deadline_changed = (
            existing_date != data.get("deadline_date")
            or existing_time != data.get("deadline_time")
        )

        extra_emails, _ = parse_extra_emails(data.get("extra_emails"))
        phone_number = (data.get("phone_number") or "").strip()

        if deadline_changed:
            cursor.execute("""
                UPDATE tasks SET
                name=%s, subject=%s, priority=%s, duration=%s,
                deadline_date=%s, deadline_time=%s, notes=%s,
                status=%s, phone_number=%s, extra_emails=%s,
                reminder_sent=0, day_before_reminder_sent=0
                WHERE id=%s AND user_id=%s
            """, (
                data.get("name"),
                data.get("subject"),
                data.get("priority"),
                data.get("duration"),
                data.get("deadline_date"),
                data.get("deadline_time"),
                data.get("notes"),
                data.get("status"),
                phone_number,
                extra_emails,
                task_id,
                session["user_id"]
            ))
        else:
            cursor.execute("""
                UPDATE tasks SET
                name=%s, subject=%s, priority=%s, duration=%s,
                deadline_date=%s, deadline_time=%s, notes=%s,
                status=%s, phone_number=%s, extra_emails=%s
                WHERE id=%s AND user_id=%s
            """, (
                data.get("name"),
                data.get("subject"),
                data.get("priority"),
                data.get("duration"),
                data.get("deadline_date"),
                data.get("deadline_time"),
                data.get("notes"),
                data.get("status"),
                phone_number,
                extra_emails,
                task_id,
                session["user_id"]
            ))
        db.commit()
        cursor.close()
        return jsonify({"message": "Task updated"})
    except Exception as e:
        print(f"❌ Error updating task: {e}")
        return jsonify({"error": "Failed to update task"}), 500
    finally:
        if db and db.is_connected():
            db.close()

@app.route("/delete-task/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    db = get_db_connection()
    if not db:
        return jsonify({"error": "Database connection failed"}), 500
    
    try:
        cursor = db.cursor()
        cursor.execute(
            "DELETE FROM tasks WHERE id=%s AND user_id=%s",
            (task_id, session["user_id"])
        )
        if cursor.rowcount == 0:
            cursor.close()
            return jsonify({"error": "Task not found"}), 404
        db.commit()
        cursor.close()
        return jsonify({"message": "Task deleted"})
    except Exception as e:
        print(f"❌ Error deleting task: {e}")
        return jsonify({"error": "Failed to delete task"}), 500
    finally:
        if db and db.is_connected():
            db.close()

# =========================
# WEEKLY PLAN ROUTES
# =========================

@app.route("/weekly-plan/<week_start>", methods=["GET"])
def get_weekly_plan(week_start):
    try:
        datetime.strptime(str(week_start), "%Y-%m-%d")
    except (TypeError, ValueError):
        return jsonify({"error": "week_start must use YYYY-MM-DD"}), 400

    db = get_db_connection()
    if not db:
        return jsonify({"error": "Database connection failed"}), 500

    try:
        cursor = db.cursor(dictionary=True)
        cursor.execute(
            "SELECT * FROM weekly_plans WHERE user_id=%s AND week_start_date=%s",
            (session["user_id"], week_start)
        )
        plan = cursor.fetchone()
        cursor.close()
        return jsonify(plan or {})
    except Exception as e:
        print(f"❌ Error fetching weekly plan: {e}")
        return jsonify({"error": "Failed to load weekly plan"}), 500
    finally:
        if db and db.is_connected():
            db.close()


@app.route("/weekly-plan", methods=["POST"])
def save_weekly_plan():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Request body must be a JSON object"}), 400

    week_start = data.get("week_start_date")
    try:
        datetime.strptime(str(week_start), "%Y-%m-%d")
    except (TypeError, ValueError):
        return jsonify({"error": "week_start_date must use YYYY-MM-DD"}), 400

    plan_fields = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
    for field in plan_fields:
        if not isinstance(data.get(field), str):
            return jsonify({"error": f"{field} must be a string"}), 400

    db = get_db_connection()
    if not db:
        return jsonify({"error": "Database connection failed"}), 500

    try:
        cursor = db.cursor()
        cursor.execute("""
        INSERT INTO weekly_plans
        (user_id, week_start_date, monday_plan, tuesday_plan, wednesday_plan, thursday_plan, friday_plan, saturday_plan, sunday_plan)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
        ON DUPLICATE KEY UPDATE
        monday_plan=%s,
        tuesday_plan=%s,
        wednesday_plan=%s,
        thursday_plan=%s,
        friday_plan=%s,
        saturday_plan=%s,
        sunday_plan=%s
        """, (
            session["user_id"],
            data["week_start_date"],
            data["monday"],
            data["tuesday"],
            data["wednesday"],
            data["thursday"],
            data["friday"],
            data["saturday"],
            data["sunday"],
            data["monday"],
            data["tuesday"],
            data["wednesday"],
            data["thursday"],
            data["friday"],
            data["saturday"],
            data["sunday"]
        ))

        db.commit()
        cursor.close()
        return jsonify({"message": "Saved successfully"})
    except Exception as e:
        print(f"❌ Error saving weekly plan: {e}")
        return jsonify({"error": "Failed to save weekly plan"}), 500
    finally:
        if db and db.is_connected():
            db.close()

# =========================
# RUN
# =========================
if __name__ == "__main__":
    threading.Thread(target=deadline_sms_scheduler, daemon=True).start()

    print("🚀 Server running...")
    app.run(debug=False)