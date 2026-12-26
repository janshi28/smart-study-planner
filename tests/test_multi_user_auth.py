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
            "reminder_sent": 0,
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
            user_id, name, subject, priority, duration, deadline_date, deadline_time, notes, status, phone = params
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
                "reminder_sent": 0,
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
        elif query.startswith("update tasks set name="):
            task = next((
                task for task in self.store.tasks
                if task["id"] == params[-2] and task["user_id"] == params[-1]
            ), None)
            if task:
                keys = (
                    "name", "subject", "priority", "duration", "deadline_date",
                    "deadline_time", "notes", "status", "phone_number",
                )
                task.update(zip(keys, params[:9]))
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


if __name__ == "__main__":
    unittest.main()
