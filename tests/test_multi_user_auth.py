import os
import unittest
from datetime import date, time
from unittest.mock import patch

os.environ["PYTHON_DOTENV_DISABLED"] = "1"
os.environ["SECRET_KEY"] = "unit-test-only-secret"
os.environ["SESSION_COOKIE_SECURE"] = "false"

import app
from werkzeug.security import check_password_hash, generate_password_hash


class MemoryStore:
    def __init__(self):
        self.users = {
            1: {
                "id": 1,
                "email": "owner@example.test",
                "password_hash": generate_password_hash("Owner-Password-123"),
            }
        }
        self.next_user_id = 2
        self.tasks = [{
            "id": 1,
            "user_id": 1,
            "name": "Owner task",
            "subject": "Math",
            "priority": 1,
            "duration": 1.0,
            "deadline_date": date(2026, 12, 30),
            "deadline_time": time(9, 5),
            "notes": "",
            "status": "todo",
            "phone_number": "+15555550123",
            "extra_emails": "",
            "reminder_sent": 0,
            "day_before_reminder_sent": 0,
            "created_at": "now",
        }]
        self.plans = [{
            "id": 1,
            "user_id": 1,
            "week_start_date": date(2026, 12, 21),
            "monday_plan": "Owner plan",
            "tuesday_plan": "",
            "wednesday_plan": "",
            "thursday_plan": "",
            "friday_plan": "",
            "saturday_plan": "",
            "sunday_plan": "",
        }]

    def connect(self):
        return MemoryConnection(self)


class MemoryCursor:
    def __init__(self, store, dictionary):
        self.store = store
        self.dictionary = dictionary
        self.rows = []
        self.rowcount = 0
        self.lastrowid = None

    def execute(self, sql, params=()):
        query = " ".join(sql.lower().split())
        self.rows = []
        self.rowcount = 0

        if query == "select count(*) from users":
            self.rows = [(len(self.store.users),)]
        elif query == "select count(*) from tasks where user_id is null":
            self.rows = [(0,)]
        elif query == "select count(*) from weekly_plans where user_id is null":
            self.rows = [(0,)]
        elif query.startswith("select id, email, password_hash from users where email="):
            user = next((u for u in self.store.users.values() if u["email"] == params[0]), None)
            self.rows = [user] if user else []
        elif query.startswith("select id, email from users where id="):
            user = self.store.users.get(params[0])
            self.rows = [{"id": user["id"], "email": user["email"]}] if user else []
        elif query.startswith("insert into users"):
            user_id = self.store.next_user_id
            self.store.next_user_id += 1
            self.store.users[user_id] = {
                "id": user_id,
                "email": params[0],
                "password_hash": params[1],
            }
            self.lastrowid = user_id
            self.rowcount = 1
        elif query.startswith("update tasks set user_id="):
            for task in self.store.tasks:
                if task["user_id"] is None:
                    task["user_id"] = params[0]
                    self.rowcount += 1
        elif query.startswith("update weekly_plans set user_id="):
            for plan in self.store.plans:
                if plan["user_id"] is None:
                    plan["user_id"] = params[0]
                    self.rowcount += 1
        elif query.startswith("alter table "):
            self.rowcount = 0
        elif query.startswith("select * from tasks where user_id="):
            self.rows = [
                dict(task) for task in self.store.tasks
                if task["user_id"] == params[0]
            ]
        elif query.startswith("insert into tasks"):
            user_id, name, subject, priority, duration, deadline_date, deadline_time, notes, status, phone, extra_emails = params
            task_id = max((task["id"] for task in self.store.tasks), default=0) + 1
            self.store.tasks.append({
                "id": task_id,
                "user_id": user_id,
                "name": name,
                "subject": subject,
                "priority": int(priority),
                "duration": float(duration),
                "deadline_date": date.fromisoformat(deadline_date),
                "deadline_time": time.fromisoformat(deadline_time),
                "notes": notes,
                "status": status,
                "phone_number": phone,
                "extra_emails": extra_emails,
                "reminder_sent": 0,
                "day_before_reminder_sent": 0,
                "created_at": "now",
            })
            self.lastrowid = task_id
            self.rowcount = 1
        elif query.startswith("update tasks set status='completed'"):
            task = next((
                task for task in self.store.tasks
                if task["id"] == params[0] and task["user_id"] == params[1]
            ), None)
            if task:
                task["status"] = "completed"
                self.rowcount = 1
        elif query.startswith("select deadline_date, deadline_time from tasks where id="):
            task = next((
                task for task in self.store.tasks
                if task["id"] == params[0] and task["user_id"] == params[1]
            ), None)
            self.rows = [{
                "deadline_date": task["deadline_date"],
                "deadline_time": task["deadline_time"],
            }] if task else []
        elif query.startswith("select t.*, u.email as owner_email from tasks t join users u"):
            dates = {str(params[0]), str(params[1])}
            matched = []
            for task in self.store.tasks:
                owner = self.store.users.get(task["user_id"])
                if (
                    owner
                    and str(task["deadline_date"]) in dates
                    and task["status"] != "completed"
                    and (
                        task.get("reminder_sent") in (None, 0)
                        or task.get("day_before_reminder_sent") in (None, 0)
                    )
                ):
                    copy = dict(task)
                    copy["owner_email"] = owner["email"]
                    matched.append(copy)
            self.rows = matched
        elif query.startswith("update tasks set day_before_reminder_sent = 1"):
            task = next((
                task for task in self.store.tasks
                if task["id"] == params[0] and task["user_id"] == params[1]
            ), None)
            if task:
                task["day_before_reminder_sent"] = 1
                self.rowcount = 1
        elif query.startswith("update tasks set reminder_sent = 1"):
            task = next((
                task for task in self.store.tasks
                if task["id"] == params[0] and task["user_id"] == params[1]
            ), None)
            if task:
                task["reminder_sent"] = 1
                self.rowcount = 1
        elif query.startswith("update tasks set name="):
            task = next((
                task for task in self.store.tasks
                if task["id"] == params[-2] and task["user_id"] == params[-1]
            ), None)
            if task:
                keys = (
                    "name", "subject", "priority", "duration", "deadline_date",
                    "deadline_time", "notes", "status", "phone_number", "extra_emails",
                )
                task.update(zip(keys, params[:10]))
                if "reminder_sent=0" in query:
                    task["reminder_sent"] = 0
                if "day_before_reminder_sent=0" in query:
                    task["day_before_reminder_sent"] = 0
                self.rowcount = 1
        elif query.startswith("select id from tasks where id="):
            task = next((
                task for task in self.store.tasks
                if task["id"] == params[0] and task["user_id"] == params[1]
            ), None)
            self.rows = [{"id": task["id"]}] if task else []
        elif query.startswith("delete from tasks where id="):
            before = len(self.store.tasks)
            self.store.tasks = [
                task for task in self.store.tasks
                if not (task["id"] == params[0] and task["user_id"] == params[1])
            ]
            self.rowcount = before - len(self.store.tasks)
        elif query.startswith("select * from weekly_plans where user_id="):
            plan = next((
                dict(plan) for plan in self.store.plans
                if plan["user_id"] == params[0] and str(plan["week_start_date"]) == params[1]
            ), None)
            self.rows = [plan] if plan else []
        elif query.startswith("insert into weekly_plans"):
            user_id, week_start, *values = params
            plan = next((
                plan for plan in self.store.plans
                if plan["user_id"] == user_id and str(plan["week_start_date"]) == week_start
            ), None)
            if not plan:
                plan = {
                    "id": max((entry["id"] for entry in self.store.plans), default=0) + 1,
                    "user_id": user_id,
                    "week_start_date": date.fromisoformat(week_start),
                }
                self.store.plans.append(plan)
            fields = (
                "monday_plan", "tuesday_plan", "wednesday_plan", "thursday_plan",
                "friday_plan", "saturday_plan", "sunday_plan",
            )
            plan.update(zip(fields, values[:7]))
            self.rowcount = 1
        else:
            raise AssertionError(f"Unhandled test SQL: {query}")

    def fetchone(self):
        return self.rows.pop(0) if self.rows else None

    def fetchall(self):
        rows = self.rows
        self.rows = []
        return rows

    def close(self):
        pass


class MemoryConnection:
    def __init__(self, store):
        self.store = store
        self.connected = True

    def cursor(self, dictionary=False):
        return MemoryCursor(self.store, dictionary)

    def commit(self):
        pass

    def rollback(self):
        pass

    def close(self):
        self.connected = False

    def is_connected(self):
        return self.connected


class MultiUserAuthTests(unittest.TestCase):
    def setUp(self):
        self.store = MemoryStore()
        self.db_patch = patch.object(app, "get_db_connection", self.store.connect)
        self.db_patch.start()
        self.registration_setting = app.ALLOW_REGISTRATION
        app.ALLOW_REGISTRATION = True
        self.client = app.app.test_client()

    def tearDown(self):
        app.ALLOW_REGISTRATION = self.registration_setting
        self.db_patch.stop()

    def csrf_headers(self, client):
        token = client.get("/auth/csrf").get_json()["csrf_token"]
        return {"X-CSRF-Token": token}

    def test_data_api_requires_login_and_csrf(self):
        self.assertEqual(self.client.get("/").status_code, 302)
        auth_page_response = self.client.get("/auth.html")
        self.assertEqual(auth_page_response.status_code, 200)
        auth_page_response.close()
        self.assertEqual(self.client.get("/app.py").status_code, 404)
        self.assertEqual(self.client.get("/tasks").status_code, 401)
        self.assertEqual(self.client.get("/weekly-plan/2026-12-21").status_code, 401)
        self.assertEqual(
            self.client.post(
                "/auth/login",
                json={"email": "owner@example.test", "password": "Owner-Password-123"},
            ).status_code,
            403,
        )

    def test_users_only_read_their_own_tasks_and_plans(self):
        new_user = app.app.test_client()
        response = new_user.post(
            "/auth/register",
            json={"email": "new@example.test", "password": "New-Password-123"},
            headers=self.csrf_headers(new_user),
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(new_user.get("/tasks").get_json(), [])
        self.assertEqual(new_user.get("/weekly-plan/2026-12-21").get_json(), {})
        headers = self.csrf_headers(new_user)
        self.assertEqual(
            new_user.put("/mark-done/1", headers=headers).status_code,
            404,
        )
        headers = self.csrf_headers(new_user)
        self.assertEqual(
            new_user.put(
                "/update-task/1",
                json={
                    "name": "stolen",
                    "subject": "Math",
                    "priority": 1,
                    "duration": 1,
                    "deadline_date": "2026-12-30",
                    "deadline_time": "09:05",
                    "phone_number": "+15555550123",
                    "notes": "",
                    "status": "todo",
                },
                headers=headers,
            ).status_code,
            404,
        )
        headers = self.csrf_headers(new_user)
        self.assertEqual(
            new_user.post(
                "/add-task",
                json={
                    "name": "New user's task",
                    "subject": "Science",
                    "priority": 2,
                    "duration": 1,
                    "deadline_date": "2026-12-31",
                    "deadline_time": "10:30",
                    "phone_number": "+15555550123",
                    "notes": "<script>alert(1)</script>",
                    "status": "todo",
                },
                headers=headers,
            ).status_code,
            200,
        )
        self.assertEqual(self.store.tasks[-1]["user_id"], 2)
        headers = self.csrf_headers(new_user)
        self.assertEqual(
            new_user.post(
                "/weekly-plan",
                json={
                    "week_start_date": "2026-12-21",
                    "monday": "New user's plan",
                    "tuesday": "",
                    "wednesday": "",
                    "thursday": "",
                    "friday": "",
                    "saturday": "",
                    "sunday": "",
                },
                headers=headers,
            ).status_code,
            200,
        )
        self.assertEqual(self.store.plans[-1]["user_id"], 2)

        owner = app.app.test_client()
        login = owner.post(
            "/auth/login",
            json={"email": "owner@example.test", "password": "Owner-Password-123"},
            headers=self.csrf_headers(owner),
        )
        self.assertEqual(login.status_code, 200)
        tasks = owner.get("/tasks").get_json()
        self.assertEqual([task["name"] for task in tasks], ["Owner task"])
        self.assertEqual(tasks[0]["deadline_date"], "2026-12-30")
        self.assertEqual(tasks[0]["deadline_time"], "09:05")
        self.assertEqual(
            owner.get("/weekly-plan/2026-12-21").get_json()["monday_plan"],
            "Owner plan",
        )

        self.assertEqual(
            new_user.delete("/delete-task/1", headers=self.csrf_headers(new_user)).status_code,
            404,
        )
        self.assertEqual(len(self.store.tasks), 2)
        self.assertEqual(self.store.tasks[0]["name"], "Owner task")

    def test_logout_clears_access_to_data_apis(self):
        headers = self.csrf_headers(self.client)
        self.assertEqual(
            self.client.post(
                "/auth/login",
                json={"email": "owner@example.test", "password": "Owner-Password-123"},
                headers=headers,
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.post("/auth/logout", headers=self.csrf_headers(self.client)).status_code,
            200,
        )
        self.assertEqual(self.client.get("/tasks").status_code, 401)

    def test_first_account_claims_legacy_rows_without_changing_them(self):
        self.store.users.clear()
        self.store.next_user_id = 1
        self.store.tasks[0]["user_id"] = None
        self.store.plans[0]["user_id"] = None
        original_task = dict(self.store.tasks[0])
        original_plan = dict(self.store.plans[0])

        runner = app.app.test_cli_runner()
        result = runner.invoke(
            args=["create-first-user"],
            input="first@example.test\nFirst-Password-123\nFirst-Password-123\n",
        )

        self.assertEqual(result.exit_code, 0, result.output)
        first_user = self.store.users[1]
        self.assertEqual(first_user["email"], "first@example.test")
        self.assertNotEqual(first_user["password_hash"], "First-Password-123")
        self.assertTrue(check_password_hash(first_user["password_hash"], "First-Password-123"))
        self.assertEqual(self.store.tasks[0]["user_id"], first_user["id"])
        self.assertEqual(self.store.plans[0]["user_id"], first_user["id"])
        original_task["user_id"] = first_user["id"]
        original_plan["user_id"] = first_user["id"]
        self.assertEqual(self.store.tasks[0], original_task)
        self.assertEqual(self.store.plans[0], original_plan)

        finalized = runner.invoke(args=["finalize-user-ownership"])
        self.assertEqual(finalized.exit_code, 0, finalized.output)

    def test_update_task_resets_reminder_only_when_deadline_changes(self):
        self.store.tasks[0]["reminder_sent"] = 1
        self.store.tasks[0]["day_before_reminder_sent"] = 1
        self.client.post(
            "/auth/login",
            json={"email": "owner@example.test", "password": "Owner-Password-123"},
            headers=self.csrf_headers(self.client),
        )
        # Same deadline -> keep both flags = 1
        res_same = self.client.put(
            "/update-task/1",
            json={
                "name": "Owner task renamed",
                "subject": "Math",
                "priority": 1,
                "duration": 1,
                "deadline_date": "2026-12-30",
                "deadline_time": "09:05",
                "phone_number": "",
                "extra_emails": "friend@example.test",
                "notes": "",
                "status": "todo",
            },
            headers=self.csrf_headers(self.client),
        )
        self.assertEqual(res_same.status_code, 200)
        self.assertEqual(self.store.tasks[0]["reminder_sent"], 1)
        self.assertEqual(self.store.tasks[0]["day_before_reminder_sent"], 1)
        self.assertEqual(self.store.tasks[0]["extra_emails"], "friend@example.test")

        # Changed deadline -> reset both flags = 0
        res_changed = self.client.put(
            "/update-task/1",
            json={
                "name": "Owner task renamed",
                "subject": "Math",
                "priority": 1,
                "duration": 1,
                "deadline_date": "2026-12-31",
                "deadline_time": "10:00",
                "phone_number": "",
                "extra_emails": "friend@example.test",
                "notes": "",
                "status": "todo",
            },
            headers=self.csrf_headers(self.client),
        )
        self.assertEqual(res_changed.status_code, 200)
        self.assertEqual(self.store.tasks[0]["reminder_sent"], 0)
        self.assertEqual(self.store.tasks[0]["day_before_reminder_sent"], 0)

    def test_weekly_plan_validates_date_format(self):
        self.client.post(
            "/auth/login",
            json={"email": "owner@example.test", "password": "Owner-Password-123"},
            headers=self.csrf_headers(self.client),
        )
        res = self.client.get("/weekly-plan/not-a-date")
        self.assertEqual(res.status_code, 400)

    def test_day_before_and_deadline_email_reminders(self):
        from datetime import datetime, timedelta
        fixed_now = datetime(2026, 12, 29, 16, 0, 0)
        self.store.tasks[0]["deadline_date"] = (fixed_now + timedelta(days=1)).date()
        self.store.tasks[0]["deadline_time"] = time(16, 0)
        self.store.tasks[0]["extra_emails"] = "mate1@example.test, mate2@example.test, owner@example.test"
        self.store.tasks[0]["reminder_sent"] = 0
        self.store.tasks[0]["day_before_reminder_sent"] = 0

        # If send_email fails, day_before flag stays 0
        with patch.object(app, "send_email", return_value=False):
            self.assertEqual(app.process_due_reminders(now=fixed_now), 0)
        self.assertEqual(self.store.tasks[0]["day_before_reminder_sent"], 0)

        # Day-before email sends to owner + deduplicated teammates
        captured = []
        def fake_send(recipients, subject, body):
            captured.append((recipients, subject, body))
            return True

        with patch.object(app, "send_email", side_effect=fake_send):
            self.assertEqual(app.process_due_reminders(now=fixed_now), 1)
            # Second run should NOT duplicate
            self.assertEqual(app.process_due_reminders(now=fixed_now), 0)

        self.assertEqual(self.store.tasks[0]["day_before_reminder_sent"], 1)
        self.assertEqual(self.store.tasks[0]["reminder_sent"], 0)
        self.assertEqual(len(captured), 1)
        self.assertEqual(captured[0][0], ["owner@example.test", "mate1@example.test", "mate2@example.test"])
        self.assertIn("Tomorrow's deadline", captured[0][1])

        # 24 hours later -> at-deadline reminder fires once
        deadline_now = fixed_now + timedelta(days=1)
        with patch.object(app, "send_email", side_effect=fake_send), \
             patch.object(app, "account_sid", ""), \
             patch.object(app, "auth_token", ""), \
             patch.object(app, "twilio_number", ""):
            self.assertEqual(app.process_due_reminders(now=deadline_now), 1)
            self.assertEqual(app.process_due_reminders(now=deadline_now), 0)

        self.assertEqual(self.store.tasks[0]["reminder_sent"], 1)
        self.assertEqual(len(captured), 2)
        self.assertIn("Deadline now", captured[1][1])

    def test_extra_emails_validation_and_optional_phone(self):
        self.client.post(
            "/auth/login",
            json={"email": "owner@example.test", "password": "Owner-Password-123"},
            headers=self.csrf_headers(self.client),
        )
        base = {
            "name": "Group project",
            "subject": "DBMS",
            "priority": 1,
            "duration": 2,
            "deadline_date": "2026-12-31",
            "deadline_time": "10:00",
            "phone_number": "",
            "notes": "",
            "status": "todo",
        }
        # 10 valid emails + empty phone -> allowed
        ten_emails = ", ".join(f"u{i}@example.test" for i in range(10))
        ok_res = self.client.post(
            "/add-task",
            json={**base, "extra_emails": ten_emails},
            headers=self.csrf_headers(self.client),
        )
        self.assertEqual(ok_res.status_code, 200)

        # 11 emails -> rejected
        eleven_emails = ", ".join(f"u{i}@example.test" for i in range(11))
        too_many = self.client.post(
            "/add-task",
            json={**base, "extra_emails": eleven_emails},
            headers=self.csrf_headers(self.client),
        )
        self.assertEqual(too_many.status_code, 400)

        # Invalid email -> rejected
        bad_email = self.client.post(
            "/add-task",
            json={**base, "extra_emails": "not-an-email"},
            headers=self.csrf_headers(self.client),
        )
        self.assertEqual(bad_email.status_code, 400)

    def test_send_email_skips_when_smtp_unconfigured(self):
        with patch.dict(os.environ, {"SMTP_HOST": "", "SMTP_USER": "", "SMTP_PASSWORD": ""}, clear=False):
            self.assertFalse(app.send_email(["student@example.test"], "Test", "Body"))

    def test_send_sms_skips_when_twilio_unconfigured(self):
        with patch.object(app, "account_sid", ""), \
             patch.object(app, "auth_token", ""), \
             patch.object(app, "twilio_number", ""):
            self.assertFalse(app.send_sms("+15555550123", "Test"))

    def test_separate_auth_pages_and_registration_flag(self):
        auth_res = self.client.get("/auth.html")
        self.assertEqual(auth_res.status_code, 200)
        auth_res.close()
        reg_res = self.client.get("/register.html")
        self.assertEqual(reg_res.status_code, 200)
        reg_res.close()

        app.ALLOW_REGISTRATION = True
        me_open = self.client.get("/auth/me").get_json()
        self.assertFalse(me_open["authenticated"])
        self.assertTrue(me_open["registration_enabled"])

        app.ALLOW_REGISTRATION = False
        me_closed = self.client.get("/auth/me").get_json()
        self.assertFalse(me_closed["registration_enabled"])
        blocked = self.client.post(
            "/auth/register",
            json={"email": "student@example.test", "password": "Student-Password-123"},
            headers=self.csrf_headers(self.client),
        )
        self.assertEqual(blocked.status_code, 403)


if __name__ == "__main__":
    unittest.main()
