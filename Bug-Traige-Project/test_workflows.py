"""Run with python test_workflows.py (requires httpx and the backend dependencies)."""
import os
from pathlib import Path
import secrets
import shutil
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient


class WorkflowTest(unittest.TestCase):
    def test_upgrade_and_assignment_lifecycle(self):
        with tempfile.TemporaryDirectory() as folder:
            original = Path.cwd()
            self.addCleanup(os.chdir, original)
            source = Path(__file__).resolve().with_name("sql_app.db")
            shutil.copyfile(source, Path(folder) / "sql_app.db")
            os.chdir(folder)
            with patch.dict(os.environ, JWT_SECRET_KEY=secrets.token_urlsafe(48)):
                self.check_workflow()
            os.chdir(original)

    def check_workflow(self):
        with sqlite3.connect("sql_app.db") as conn:
            original_count = conn.execute("SELECT COUNT(*) FROM issue_assignments").fetchone()[0]
        from app.main import app
        from app.database import migrate_sqlite, SessionLocal
        from app.auth import create_access_token, get_password_hash
        from app.models_db import UserDB, EmployeeDB, IssueAssignmentDB
        from app.models import Issue, Severity

        migrate_sqlite()
        with SessionLocal() as db:
            self.assertEqual(db.query(IssueAssignmentDB).count(), original_count)
            db.add(UserDB(username="review-admin", role="admin", email="review@example.invalid",
                          hashed_password=get_password_hash(secrets.token_urlsafe(20))))
            db.commit()
        headers = {"Authorization": "Bearer " + create_access_token({"sub": "review-admin"})}
        with TestClient(app) as client:
            signup = {"username": "worker", "email": "work@example.invalid", "password": "examplesecret"}
            self.assertEqual(client.post("/register", json={**signup, "role": "admin"}).status_code, 400)
            self.assertEqual(client.post("/register", json=signup).status_code, 200)
            token = client.post("/login", data=signup).json()["access_token"]
            employee = {"Authorization": "Bearer " + token}
            self.assertEqual(client.get("/admin/session").status_code, 401)
            self.assertEqual(client.get("/admin/session", headers=employee).status_code, 403)
            self.assertEqual(client.get("/admin/session", headers=headers).json()["data"]["role"], "admin")
            with SessionLocal() as db:
                self.assertTrue(all(user.disabled for user in db.query(UserDB).filter(
                    UserDB.role == "admin", UserDB.username != "review-admin")))
                emp = db.query(EmployeeDB).filter_by(email=signup["email"]).one()
                emp_id = emp.id
            with client.websocket_connect("/ws/notifications") as ws:
                ws.send_text(token)
                self.assertEqual(ws.receive_json()["event"], "connected")
                report = Issue(id=991234567, number=42, title="Service unavailable", url="https://example.invalid/42")
                with patch("app.main.fetch_issues", return_value=[report]), patch(
                    "app.services.triage_service.classify_severity", return_value=Severity.CRITICAL
                ):
                    for _ in range(2):
                        res = client.post("/triage", headers=headers, json={"owner": "demo", "repo": "test"})
                        self.assertEqual(res.status_code, 200, res.text)
                    event = ws.receive_json()
                notes = client.get("/employee/notifications", headers=employee).json()["data"]
                self.assertEqual([n["id"] for n in notes], [event["message_id"]])
                self.assertEqual(client.put(f"/employee/notifications/{notes[0]['id']}/read", headers=employee).status_code, 200)
                message = client.post("/admin/notifications/send", headers=headers, json={
                    "employee_ids": [emp_id], "title": "Test", "message": "Update",
                })
                self.assertEqual(message.status_code, 200, message.text)
                self.assertGreater(ws.receive_json()["message_id"], notes[0]["id"])
            with patch("app.employee_routes.get_github_issue_status", return_value="open") as status:
                project = client.get("/employee/tasks", headers=employee).json()["data"][0]
                status.assert_called_once_with("demo", "test", 42)
            task = project["tasks"][0]
            self.assertEqual((task["priority"], task["github_issue_number"]), ("CRITICAL", 42))
            path = f"/employee/tasks/{task['id']}/status"
            for state, expected in [("DONE", 0), ("DONE", 0), ("REVIEW", 25)]:
                self.assertEqual(client.put(path, headers=employee, json={"status": state}).status_code, 200)
                with SessionLocal() as db:
                    self.assertEqual(db.get(EmployeeDB, emp_id).workload, expected)
            board = client.get("/dashboard/sprint", params={"project_id": project["project_id"]}, headers=headers)
            self.assertEqual(board.json()["data"]["review"][0]["github_issue_number"], 42)
            created = client.post("/employee/tasks", json={"title": "Verify fix", "priority": "HIGH",
                                  "project_id": project["project_id"]}, headers=employee)
            self.assertEqual(created.status_code, 200, created.text)
            saved = client.get("/employee/tasks?type=task", headers=employee).json()["data"][0]["tasks"]
            self.assertEqual(saved[0]["id"], created.json()["data"]["id"])

            with patch("app.employee_routes.get_github_issue_status", return_value="closed"):
                closed = client.get("/employee/tasks?type=issue", headers=employee).json()["data"]
                self.assertEqual(closed[0]["tasks"][0]["status"], "DONE")
            other = {"username": "second", "email": "second@example.invalid", "password": "othersecret"}
            self.assertEqual(client.post("/register", json=other).status_code, 200)
            other_token = client.post("/login", data=other).json()["access_token"]
            other_headers = {"Authorization": "Bearer " + other_token}
            self.assertEqual(client.get("/employee/tasks", headers=other_headers).json()["data"], [])
            with SessionLocal() as db:
                second_id = db.query(EmployeeDB).filter_by(email=other["email"]).one().id
            manual_id = created.json()["data"]["id"]
            assigned = client.post(f"/admin/issues/{manual_id}/assign", params={"employee_id": second_id},
                                   headers=headers)
            self.assertEqual(assigned.status_code, 200, assigned.text)
            with SessionLocal() as db:
                self.assertEqual(db.get(EmployeeDB, emp_id).workload, 0)
                self.assertEqual(db.get(EmployeeDB, second_id).workload, 25)
            imported = client.get("/admin/issues/assigned", headers=headers).json()["data"]
            self.assertTrue(any(i["id"] == manual_id for group in imported for i in group["issues"]))
            with client.websocket_connect("/ws/notifications") as ws:
                from starlette.websockets import WebSocketDisconnect
                ws.send_text("invalid")
                with self.assertRaises(WebSocketDisconnect) as error:
                    ws.receive_json()
                self.assertEqual(error.exception.code, 1008)


if __name__ == "__main__":
    unittest.main()
