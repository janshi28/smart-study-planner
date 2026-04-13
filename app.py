from flask import Flask, request, jsonify
from flask_cors import CORS
import mysql.connector
from mysql.connector import Error
import os
import threading
import time
from datetime import datetime, date, timedelta
from twilio.rest import Client

app = Flask(__name__)
CORS(app)

# =========================
# TWILIO CONFIG
# =========================
account_sid = os.getenv("TWILIO_ACCOUNT_SID", "")
auth_token = os.getenv("TWILIO_AUTH_TOKEN", "")
twilio_number = os.getenv("TWILIO_PHONE", "+16812992208")

# =========================
# OWNER NUMBER (Morning Plan SMS only)
# =========================
OWNER_PHONE = os.getenv("OWNER_PHONE", "+919392520644")

# =========================
# DATABASE CONNECTION
# =========================
def get_db_connection():
    try:
        connection = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", ""),
            database=os.getenv("DB_NAME", "smart_study_planner")
        )
        return connection
    except Error as e:
        print("❌ Database connection error:", e)
        return None

# =========================
# SEND SMS FUNCTION
# =========================
def send_sms(to_number, message):
    try:
        if not to_number or not str(to_number).strip():
            print("⚠️ No phone number provided. SMS skipped.")
            return

        client = Client(account_sid, auth_token)
        client.messages.create(
            body=message,
            from_=twilio_number,
            to=to_number
        )
        print(f"✅ SMS sent to {to_number}")
    except Exception as e:
        print(f"❌ SMS sending failed to {to_number}: {e}")

# =========================
# MORNING OWNER SMS
# =========================
def morning_sms_scheduler():
    print("🌅 Morning SMS scheduler started...")

    while True:
        try:
            now = datetime.now()
            current_hour = now.hour
            current_minute = now.minute
            today_date = date.today().strftime("%Y-%m-%d")

            # Sends between 6:00 and 6:02 AM only
            if current_hour == 6 and current_minute <= 2:
                print("⏰ Morning plan time reached! Sending today's plan to owner...")

                db = get_db_connection()
                if db:
                    cursor = db.cursor(dictionary=True)

                    cursor.execute("""
                        SELECT * FROM tasks
                        WHERE deadline_date = %s AND status != 'completed'
                        ORDER BY deadline_time ASC
                    """, (today_date,))

                    tasks = cursor.fetchall()

                    if tasks:
                        message = "🌅 Good Morning! Today's Plan:\n\n"

                        for i, task in enumerate(tasks, start=1):
                            task_time = str(task['deadline_time']) if task['deadline_time'] else "No Time"
                            message += f"{i}. {task['name']} ({task['subject']}) at {task_time}\n"

                        message += "\n✨ Stay focused and have a productive day!"
                        send_sms(OWNER_PHONE, message)
                    else:
                        print("📭 No tasks for today.")

                    cursor.close()
                    db.close()

                # Prevent duplicate sends during 6:00–6:02 window
                time.sleep(180)

        except Exception as e:
            print("❌ Morning scheduler error:", e)

        time.sleep(30)

# =========================
# DEADLINE REMINDER SMS
# =========================
def deadline_sms_scheduler():
    print("⏰ Deadline SMS scheduler started...")

    while True:
        try:
            now = datetime.now()
            current_date = now.strftime("%Y-%m-%d")
            current_time = now.strftime("%H:%M")

            db = get_db_connection()
            if db:
                cursor = db.cursor(dictionary=True)

                print(f"🔍 Checking deadline reminders at {current_date} {current_time}")

                cursor.execute("""
                    SELECT * FROM tasks
                    WHERE deadline_date = %s
                      AND TIME_FORMAT(deadline_time, '%%H:%%i') = %s
                      AND status != 'completed'
                      AND (reminder_sent IS NULL OR reminder_sent = 0)
                """, (current_date, current_time))

                tasks = cursor.fetchall()

                for task in tasks:
                    phone = (task.get("phone_number") or "").strip()

                    if not phone:
                        print(f"⚠️ Task ID {task['id']} has no phone number. Skipping SMS.")
                        continue

                    message = (
                        f"📚 Smart Study Reminder\n\n"
                        f"Task: {task['name']}\n"
                        f"Subject: {task['subject']}\n"
                        f"Deadline: {task['deadline_date']} {task['deadline_time']}\n\n"
                        f"⏳ Time is up! Please complete it now."
                    )

                    send_sms(phone, message)

                    cursor.execute(
                        "UPDATE tasks SET reminder_sent = 1 WHERE id = %s",
                        (task["id"],)
                    )
                    db.commit()

                    print(f"✅ Reminder marked sent for task ID {task['id']}")

                cursor.close()
                db.close()

        except Exception as e:
            print("❌ Deadline scheduler error:", e)

        # Check every 30 seconds
        time.sleep(30)

# =========================
# TODAY & TOMORROW DEADLINE NOTIFICATIONS
# =========================
def daily_deadline_notification_scheduler():
    print("📅 Daily deadline notification scheduler started...")
    
    sent_today = set()
    sent_tomorrow = set()

    while True:
        try:
            now = datetime.now()
            today_date = date.today().strftime("%Y-%m-%d")
            tomorrow_date = (date.today() + timedelta(days=1)).strftime("%Y-%m-%d")

            db = get_db_connection()
            if db:
                cursor = db.cursor(dictionary=True)

                # Check for TODAY's deadlines (send once per day at 9 AM)
                if now.hour == 9 and now.minute == 0:
                    print(f"\n📌 Checking TODAY's deadlines for {today_date}...")

                    cursor.execute("""
                        SELECT * FROM tasks
                        WHERE deadline_date = %s
                          AND status != 'completed'
                    """, (today_date,))

                    today_tasks = cursor.fetchall()

                    for task in today_tasks:
                        task_id = task.get("id")
                        phone = (task.get("phone_number") or "").strip()

                        if not phone or task_id in sent_today:
                            continue

                        message = (
                            f"📌 DEADLINE ALERT - TODAY!\n\n"
                            f"Task: {task['name']}\n"
                            f"Subject: {task['subject']}\n"
                            f"Deadline: TODAY at {task['deadline_time']}\n\n"
                            f"⏰ This is your deadline - Complete it today!"
                        )

                        send_sms(phone, message)
                        sent_today.add(task_id)
                        print(f"✅ TODAY notification sent for task ID {task_id}")

                # Check for TOMORROW's deadlines (send once per day at 8 PM)
                if now.hour == 20 and now.minute == 0:
                    print(f"\n📌 Checking TOMORROW's deadlines for {tomorrow_date}...")

                    cursor.execute("""
                        SELECT * FROM tasks
                        WHERE deadline_date = %s
                          AND status != 'completed'
                    """, (tomorrow_date,))

                    tomorrow_tasks = cursor.fetchall()

                    for task in tomorrow_tasks:
                        task_id = task.get("id")
                        phone = (task.get("phone_number") or "").strip()

                        if not phone or task_id in sent_tomorrow:
                            continue

                        message = (
                            f"📌 DEADLINE ALERT - TOMORROW!\n\n"
                            f"Task: {task['name']}\n"
                            f"Subject: {task['subject']}\n"
                            f"Deadline: TOMORROW at {task['deadline_time']}\n\n"
                            f"⏰ This is your deadline - Start preparing now!"
                        )

                        send_sms(phone, message)
                        sent_tomorrow.add(task_id)
                        print(f"✅ TOMORROW notification sent for task ID {task_id}")

                cursor.close()
                db.close()

                # Reset tracking at midnight
                if now.hour == 0 and now.minute == 0:
                    sent_today.clear()
                    sent_tomorrow.clear()
                    print("🔄 Notification tracking reset for new day")

        except Exception as e:
            print("❌ Daily deadline notification scheduler error:", e)

        # Check every 1 minute
        time.sleep(60)

# =========================
# HOME ROUTE
# =========================
@app.route("/")
def home():
    return "Smart Study Planner Backend Running ✅"

# =========================
# GET ALL TASKS
# =========================
@app.route("/tasks", methods=["GET"])
def get_tasks():
    try:
        db = get_db_connection()
        if not db:
            return jsonify({"error": "Database connection failed"}), 500

        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM tasks ORDER BY created_at DESC")
        tasks = cursor.fetchall()

        for task in tasks:
            if "deadline_time" in task and task["deadline_time"] is not None:
                task["deadline_time"] = str(task["deadline_time"])
            if "deadline_date" in task and task["deadline_date"] is not None:
                task["deadline_date"] = str(task["deadline_date"])
            if "completed_at" in task and task["completed_at"] is not None:
                task["completed_at"] = str(task["completed_at"])

        cursor.close()
        db.close()

        return jsonify(tasks)

    except Exception as e:
        print("❌ ERROR in /tasks:", e)
        return jsonify({"error": str(e)}), 500

# =========================
# ADD NEW TASK
# =========================
@app.route("/add-task", methods=["POST"])
def add_task():
    try:
        data = request.json

        print("\n📥 RECEIVED DATA:")
        print(data)

        db = get_db_connection()
        if not db:
            return jsonify({"error": "Database connection failed"}), 500

        cursor = db.cursor()

        sql = """
        INSERT INTO tasks 
        (name, subject, priority, duration, deadline_date, deadline_time, notes, status, phone_number, reminder_sent)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """

        values = (
            data.get("name"),
            data.get("subject"),
            int(data.get("priority", 2)),
            float(data.get("duration", 0)),
            data.get("deadline_date"),
            data.get("deadline_time"),
            data.get("notes", ""),
            data.get("status", "todo"),
            data.get("phone_number", ""),
            0
        )

        print("\n📤 VALUES GOING TO MYSQL:")
        print(values)

        cursor.execute(sql, values)
        db.commit()

        new_id = cursor.lastrowid

        cursor.close()
        db.close()

        return jsonify({
            "message": "Task added successfully!",
            "id": new_id
        })

    except Exception as e:
        print("❌ ERROR in /add-task:", e)
        return jsonify({"error": str(e)}), 500

# =========================
# UPDATE TASK
# =========================
@app.route("/update-task/<int:task_id>", methods=["PUT"])
def update_task(task_id):
    try:
        data = request.json

        db = get_db_connection()
        if not db:
            return jsonify({"error": "Database connection failed"}), 500

        cursor = db.cursor()

        sql = """
        UPDATE tasks
        SET name=%s,
            subject=%s,
            priority=%s,
            duration=%s,
            deadline_date=%s,
            deadline_time=%s,
            notes=%s,
            status=%s,
            phone_number=%s,
            reminder_sent=0
        WHERE id=%s
        """

        values = (
            data.get("name"),
            data.get("subject"),
            int(data.get("priority", 2)),
            float(data.get("duration", 0)),
            data.get("deadline_date"),
            data.get("deadline_time"),
            data.get("notes", ""),
            data.get("status", "todo"),
            data.get("phone_number", ""),
            task_id
        )

        cursor.execute(sql, values)
        db.commit()

        cursor.close()
        db.close()

        return jsonify({"message": "Task updated successfully!"})

    except Exception as e:
        print("❌ ERROR in /update-task:", e)
        return jsonify({"error": str(e)}), 500

# =========================
# MARK TASK AS COMPLETED
# =========================
@app.route("/complete-task/<int:task_id>", methods=["PUT"])
def complete_task(task_id):
    try:
        db = get_db_connection()
        if not db:
            return jsonify({"error": "Database connection failed"}), 500

        cursor = db.cursor()
        cursor.execute("""
            UPDATE tasks
            SET status='completed',
                completed_at=NOW()
            WHERE id=%s
        """, (task_id,))
        db.commit()

        cursor.close()
        db.close()

        return jsonify({"message": "Task marked as completed!"})

    except Exception as e:
        print("❌ ERROR in /complete-task:", e)
        return jsonify({"error": str(e)}), 500

# =========================
# DELETE TASK
# =========================
@app.route("/delete-task/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    try:
        db = get_db_connection()
        if not db:
            return jsonify({"error": "Database connection failed"}), 500

        cursor = db.cursor()
        cursor.execute("DELETE FROM tasks WHERE id=%s", (task_id,))
        db.commit()

        cursor.close()
        db.close()

        return jsonify({"message": "Task deleted successfully!"})

    except Exception as e:
        print("❌ ERROR in /delete-task:", e)
        return jsonify({"error": str(e)}), 500

# =========================
# GET WEEKLY PLAN
# =========================
@app.route("/get-weekly-plan", methods=["POST"])
def get_weekly_plan():
    try:
        data = request.json
        week_start_date = data.get("week_start_date")

        db = get_db_connection()
        if not db:
            return jsonify({"error": "Database connection failed"}), 500

        cursor = db.cursor(dictionary=True)
        cursor.execute("""
            SELECT monday_plan, tuesday_plan, wednesday_plan, thursday_plan, 
                   friday_plan, saturday_plan, sunday_plan
            FROM weekly_plans
            WHERE week_start_date = %s
        """, (week_start_date,))

        result = cursor.fetchone()
        cursor.close()
        db.close()

        if result:
            return jsonify({
                "monday": result.get("monday_plan") or "",
                "tuesday": result.get("tuesday_plan") or "",
                "wednesday": result.get("wednesday_plan") or "",
                "thursday": result.get("thursday_plan") or "",
                "friday": result.get("friday_plan") or "",
                "saturday": result.get("saturday_plan") or "",
                "sunday": result.get("sunday_plan") or ""
            })
        else:
            return jsonify({
                "monday": "", "tuesday": "", "wednesday": "", "thursday": "",
                "friday": "", "saturday": "", "sunday": ""
            })

    except Exception as e:
        print("❌ ERROR in /get-weekly-plan:", e)
        return jsonify({"error": str(e)}), 500

# =========================
# SAVE WEEKLY PLAN
# =========================
@app.route("/save-weekly-plan", methods=["POST"])
def save_weekly_plan():
    try:
        data = request.json
        week_start_date = data.get("week_start_date")

        db = get_db_connection()
        if not db:
            return jsonify({"error": "Database connection failed"}), 500

        cursor = db.cursor()

        # Check if record exists
        cursor.execute("SELECT id FROM weekly_plans WHERE week_start_date = %s", (week_start_date,))
        existing = cursor.fetchone()

        if existing:
            # Update existing record
            sql = """
            UPDATE weekly_plans
            SET monday_plan=%s, tuesday_plan=%s, wednesday_plan=%s, thursday_plan=%s,
                friday_plan=%s, saturday_plan=%s, sunday_plan=%s
            WHERE week_start_date=%s
            """
            values = (
                data.get("monday", ""),
                data.get("tuesday", ""),
                data.get("wednesday", ""),
                data.get("thursday", ""),
                data.get("friday", ""),
                data.get("saturday", ""),
                data.get("sunday", ""),
                week_start_date
            )
        else:
            # Insert new record
            sql = """
            INSERT INTO weekly_plans 
            (week_start_date, monday_plan, tuesday_plan, wednesday_plan, thursday_plan, 
             friday_plan, saturday_plan, sunday_plan)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """
            values = (
                week_start_date,
                data.get("monday", ""),
                data.get("tuesday", ""),
                data.get("wednesday", ""),
                data.get("thursday", ""),
                data.get("friday", ""),
                data.get("saturday", ""),
                data.get("sunday", "")
            )

        cursor.execute(sql, values)
        db.commit()
        cursor.close()
        db.close()

        return jsonify({"message": "Weekly plan saved successfully!"})

    except Exception as e:
        print("❌ ERROR in /save-weekly-plan:", e)
        return jsonify({"error": str(e)}), 500

# =========================
# START SCHEDULERS + RUN APP
# =========================
if __name__ == "__main__":
    threading.Thread(target=morning_sms_scheduler, daemon=True).start()
    threading.Thread(target=deadline_sms_scheduler, daemon=True).start()
    threading.Thread(target=daily_deadline_notification_scheduler, daemon=True).start()

    print("🚀 Flask app + SMS schedulers running...")
    app.run(host="0.0.0.0", port=5000, debug=True)