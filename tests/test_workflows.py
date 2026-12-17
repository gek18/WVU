import io
import re
from unittest.mock import patch
import tempfile
import uuid
from sqlalchemy import text
import unittest
from pathlib import Path

from app import create_app
from app.extensions import db
from app.models import Issue, IssueRating, IssueStatusHistory, MaintenanceSkill, Room, RoomAssignment, User


class ApplicationWorkflowTests(unittest.TestCase):
    def setUp(self):
        uploads = tempfile.TemporaryDirectory()
        self.addCleanup(uploads.cleanup)
        self.upload_dir = Path(uploads.name)
        self.schema = "test_" + uuid.uuid4().hex
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-secret-key",
            "WTF_CSRF_ENABLED": False,
            "SQLALCHEMY_ENGINE_OPTIONS": {"connect_args": {"options": f"-c search_path={self.schema}"}},
            "UPLOAD_FOLDER": str(self.upload_dir),
        })
        self.context = self.app.app_context()
        self.context.push()
        self.addCleanup(self.cleanup_database)
        db.session.execute(text(f"CREATE SCHEMA {self.schema}"))
        db.session.commit()
        db.create_all()
        self.client = self.app.test_client()
        self.manager = self.make_user("manager@example.test", "manager")
        self.student = self.make_user("student@example.test", "student")
        self.other_student = self.make_user("other@example.test", "student")
        self.technician = self.make_user("tech@example.test", "technician")
        self.room = Room(building="A Blok", number="101", floor=1, capacity=1)
        db.session.add(self.room)
        db.session.commit()

    def cleanup_database(self):
        db.session.remove()
        with db.engine.begin() as connection:
            connection.execute(text(f"DROP SCHEMA IF EXISTS {self.schema} CASCADE"))
        db.engine.dispose()
        self.context.pop()

    def make_user(self, email, role):
        user = User(name=email.split("@")[0].title(), email=email, role=role)
        user.set_password("password123")
        db.session.add(user)
        db.session.commit()
        return user

    def login(self, email):
        role = {
            "manager@example.test": "manager",
            "student@example.test": "student",
            "other@example.test": "student",
            "tech@example.test": "technician",
        }.get(email, "student")
        response = self.client.post(f"/login/{role}", data={"email": email, "password": "password123"})
        self.assertEqual(response.status_code, 302)
        return response

    def assign_room(self, student=None):
        student = student or self.student
        db.session.add(RoomAssignment(student_id=student.id, room_id=self.room.id, assigned_by_id=self.manager.id))
        db.session.commit()

    def make_issue(self, student=None, room=None, **kwargs):
        issue = Issue(
            student_id=(student or self.student).id,
            room_id=(room or self.room).id,
            title=kwargs.get("title", "Broken sink"),
            description=kwargs.get("description", "Water is leaking under the sink."),
            status=kwargs.get("status", "open"),
            technician_id=kwargs.get("technician_id"),
        )
        db.session.add(issue)
        db.session.flush()
        db.session.add(IssueStatusHistory(issue_id=issue.id, changed_by_id=self.student.id, to_status="open", note="Created"))
        db.session.commit()
        return issue

    def test_password_reset_and_required_change(self):
        from flask import g
        self.assign_room()
        issue = self.make_issue(technician_id=self.technician.id, status="assigned")
        db.session.commit()
        for user, directory in [(self.student, "/students"), (self.technician, "/rooms")]:
            g.pop("_login_user", None)
            old = self.app.test_client()
            login = f"/login/{user.role}"
            creds = dict(email=user.email, password="password123", remember="on")
            self.assertEqual(old.post(login, data=creds).status_code, 302)
            g.pop("_login_user", None)
            self.login(self.manager.email)
            path = f"/users/{user.id}/reset-password"
            self.assertIn(path, self.client.get(directory).text)
            temporary = uuid.uuid4().hex
            data = dict(new_password=temporary, confirm_password=temporary)
            self.assertEqual(self.client.post(path, data=data).status_code, 400)
            self.assertTrue(user.check_password(creds["password"]))
            result = self.client.post(path, data=dict(data, current_password=creds["password"]))
            self.assertEqual(result.status_code, 302)
            self.assertTrue(user.must_change_password)
            self.assertNotIn(temporary, user.password_hash)
            self.client.post("/logout")
            g.pop("_login_user", None)
            self.assertEqual(old.get("/api/issues").status_code, 401)
            self.assertEqual(self.client.post(login, data=creds).status_code, 401)
            creds["password"] = temporary
            self.assertEqual(self.client.post(login, data=creds).location, "/change-password")
            self.assertEqual(self.client.get("/dashboard").location, "/change-password")
            self.assertEqual(self.client.post("/issues/new").location, "/change-password")
            self.assertEqual(self.client.get("/api/issues").status_code, 403)
            self.assertEqual(self.client.post("/api/issues").status_code, 403)
            self.assertEqual(self.client.get("/change-password").status_code, 200)
            new = uuid.uuid4().hex
            data = dict(current_password=temporary, new_password=new, confirm_password=new)
            self.assertEqual(self.client.post("/change-password", data=data).location, "/dashboard")
            self.assertFalse(user.must_change_password)
            self.assertEqual(self.client.get("/dashboard").status_code, 200)
            self.client.post("/logout")
            self.assertEqual(self.client.post(login, data=creds).status_code, 401)
            self.assertEqual(self.client.post(login, data=dict(creds, password=new)).status_code, 302)
            self.client.post("/logout")
        self.assertEqual(self.room.occupants_count, 1)
        self.assertEqual(issue.technician_id, self.technician.id)
        self.assertEqual(issue.student_id, self.student.id)

    def test_password_csrf_and_session_revocation(self):
        from flask import g
        self.login(self.manager.email)
        self.app.config["WTF_CSRF_ENABLED"] = True
        reset = f"/users/{self.student.id}/reset-password"
        new = uuid.uuid4().hex
        data = dict(current_password="password123", new_password=new, confirm_password=new)
        for path in (reset, "/change-password"):
            self.assertEqual(self.client.post(path, data=data).status_code, 400)
        self.assertFalse(self.student.must_change_password)
        self.assertEqual(self.manager.session_version, 0)
        old = self.app.test_client()
        old.set_cookie("session", self.client.get_cookie("session").value)
        page = self.client.get("/change-password").text
        token = re.search(r'name="csrf_token" value="([^"]+)"', page)[1]
        response = self.client.post("/change-password", data=dict(data, csrf_token=token))
        self.assertEqual(response.status_code, 302)
        g.pop("_login_user", None)
        self.assertEqual(old.get("/api/issues").status_code, 401)
        g.pop("_login_user", None)
        self.assertEqual(self.client.get("/dashboard").status_code, 200)

    def test_password_access_and_validation(self):
        path = f"/users/{self.student.id}/reset-password"
        self.assertEqual(self.client.get("/change-password").status_code, 302)
        for user in (self.student, self.technician, self.manager):
            self.login(user.email)
            if user.role != "manager":
                self.assertEqual(self.client.post(path).status_code, 403)
            else:
                self.assertEqual(self.client.get(f"/users/{user.id}/reset-password").status_code, 404)
            old = "password123"
            new = uuid.uuid4().hex
            for current, value, confirm in [(old, "x", "x"), (old, old, old),
                                            (old, new, old), ("wrong", new, new)]:
                result = self.client.post("/change-password", data=dict(
                    current_password=current, new_password=value, confirm_password=confirm))
                self.assertEqual(result.status_code, 400)
                self.assertNotIn(new, result.text)
                self.assertTrue(user.check_password(old))
            self.assertEqual(self.client.post("/change-password", data=dict(
                current_password=old, new_password=new, confirm_password=new)).status_code, 302)
            self.assertTrue(user.check_password(new))
            self.assertEqual(self.client.get("/dashboard").status_code, 200)
            self.client.post("/logout")

    def test_student_directory_edit_and_delete(self):
        self.login(self.manager.email)
        sid = self.student.id
        path = f"/students/{sid}"
        page = self.client.get("/students?q=STUDENT@").text
        self.assertIn(self.student.email, page)
        self.assertNotIn(self.other_student.email, page)
        self.client.post(path + "/edit", data=dict(name="Ada Kaya", email="OTHER@example.test"))
        self.assertEqual(self.student.name, "Student")
        self.client.post(path + "/edit", data=dict(name="Ada Kaya", email="ADA@example.test"))
        self.assertIn("ada@example.test", self.client.get("/students?q=Kaya").text)
        self.client.post(path + "/delete")
        self.assertIsNotNone(db.session.get(User, sid))
        self.client.post(path + "/delete", data={"confirm": "yes"})
        self.assertIsNone(db.session.get(User, sid))

    def test_transfer_preserves_history_and_rejects_full_room(self):
        self.assign_room()
        target = Room(building="B", number="203", capacity=1)
        db.session.add(target)
        issue = self.make_issue()
        db.session.commit()
        self.login(self.manager.email)
        path = f"/students/{self.student.id}"
        self.client.post(path + "/move", data=dict(room_id=target.id))
        self.assertEqual(target.occupants_count, 1)
        self.assertIsNotNone(self.room.assignments[0].end_date)
        self.assertEqual(issue.room_id, self.room.id)
        self.assign_room(self.other_student)
        self.client.post(path + "/move", data=dict(room_id=self.room.id))
        self.assertEqual(target.active_assignments[0].student_id, self.student.id)
        self.client.post(path + "/delete", data={"confirm": "yes"})
        self.assertIsNotNone(db.session.get(User, self.student.id))

    def test_student_disable_and_reactivate(self):
        from flask import g
        self.assign_room()
        self.assign_history_id = self.room.active_assignments[0].id
        path = f"/students/{self.student.id}"
        old = self.app.test_client()
        credentials = dict(email=self.student.email, password="password123", remember="on")
        self.assertEqual(old.post("/login/student", data=credentials).status_code, 302)
        g.pop("_login_user", None)
        self.login(self.manager.email)
        self.assertEqual(self.client.post(path + "/disable").status_code, 302)
        self.assertFalse(self.student.is_active)
        self.assertEqual(self.room.occupants_count, 0)
        self.client.post("/dashboard/assign", data=dict(student_id=self.student.id, room_id=self.room.id))
        self.assertEqual(self.room.occupants_count, 0)
        self.assertNotIn("<bdi>Student</bdi>", self.client.get("/dashboard").text)
        self.assertNotIn(">Student</option>", self.client.get("/rooms").text)
        self.client.post(path + "/delete", data={"confirm": "yes"})
        self.assertIsNotNone(db.session.get(RoomAssignment, self.assign_history_id).end_date)
        g.pop("_login_user", None)
        self.assertEqual(old.get("/dashboard").status_code, 302)
        self.assertEqual(old.post("/login/student", data=credentials).status_code, 401)
        g.pop("_login_user", None)
        self.client.post(path + "/enable")
        self.assertIn("<bdi>Student</bdi>", self.client.get("/dashboard").text)
        g.pop("_login_user", None)
        self.assertEqual(old.get("/dashboard").status_code, 302)
        self.assertEqual(old.post("/login/student", data=credentials).status_code, 302)

    def test_students_manager_only(self):
        for user in (self.student, self.technician):
            self.login(user.email)
            self.assertEqual(self.client.get("/students").status_code, 403)
            for action in ("delete", "move", "edit", "disable", "enable"):
                self.assertEqual(self.client.post(f"/students/{self.other_student.id}/{action}").status_code, 403)
            self.client.post("/logout")
        self.login(self.manager.email)
        self.assertEqual(self.client.post(f"/students/{self.technician.id}/disable").status_code, 404)

    def test_photo_limit_and_inline_error(self):
        self.assign_room()
        self.login(self.student.email)
        self.app.config["WTF_CSRF_ENABLED"] = True
        form = self.client.get("/issues/new").text
        token = re.search(r'name="csrf_token" value="([^"]+)"', form)[1]
        limit = 5 * 1024 * 1024

        def upload(size):
            photo = b"\x89PNG\r\n\x1a\n".ljust(size, b"0")
            response = self.client.post("/issues/new", data={
                "csrf_token": token,
                "title": "Broken lamp", "description": "The light is off.",
                "photo": (io.BytesIO(photo), "lamp.png"),
            })
            self.addCleanup(response.request.input_stream.close)
            return response

        for size in (limit + 1, limit * 2):
            response = upload(size)
            self.assertEqual(response.status_code, 413)
            self.assertIn('id="photo-error"', response.text)
            self.assertIn('id="photo"', response.text)
            if size == limit + 1:
                self.assertIn("Broken lamp", response.text)
                self.assertIn("The light is off.", response.text)
        self.assertIsNone(db.session.scalar(db.select(Issue)))
        self.assertEqual(upload(limit).status_code, 302)

    def test_issue_alerts_follow_assignment_and_work_start(self):
        issue = self.make_issue()
        for _ in range(9):
            self.make_issue(status="closed", technician_id=self.technician.id)
        db.session.commit()
        self.login(self.manager.email)
        path = f"/issues/{issue.id}"
        page = self.client.get("/dashboard").text
        self.assertIn("Teknisyen bekleyen arızalar (1)", page)
        self.assertIn(path + "#assignment", page)
        self.client.post(path + "/assign", data={"technician_id": self.technician.id})
        self.assertNotIn('id="issue-alerts"', self.client.get("/dashboard").text)
        self.client.post("/logout")
        self.login(self.student.email)
        self.assertNotIn('id="issue-alerts"', self.client.get("/dashboard").text)
        self.client.post("/logout")
        other = self.make_user("second@example.test", "technician")
        self.make_issue(status="assigned", technician_id=other.id, title="Other job")
        db.session.commit()
        self.login(self.technician.email)
        page = self.client.get("/dashboard").text
        self.assertIn("Yeni görevlerim (1)", page)
        self.assertNotIn("Other job", page)
        self.client.post(path + "/status", data={"status": "in_progress"})
        page = self.client.get("/dashboard").text
        self.assertNotIn('id="issue-alerts"', page)
        self.assertIn(issue.title, page)

    def test_waiting_students_dashboard(self):
        self.assign_room()
        self.room.capacity = 3
        db.session.commit()
        self.client.post("/register", data=dict(name="Yeni Öğrenci", email="new@example.test",
                                                password=uuid.uuid4().hex))
        self.assertNotIn("waiting-students", self.client.get("/dashboard").text)
        self.client.post("/logout")
        self.login(self.manager.email)
        page = self.client.get("/dashboard").text
        self.assertIn("Oda bekleyen öğrenciler (2)", page)
        student = db.session.scalar(db.select(User).filter_by(email="new@example.test"))
        self.assertIn(student.created_at.strftime("%d.%m.%Y"), page)
        self.assertLess(page.index(student.name), page.index(self.other_student.name))
        for lang, title in [("en", "Students waiting for a room (2)"), ("ar", "طلاب بانتظار غرفة (2)")]:
            self.client.get("/language/" + lang)
            self.assertIn(title, self.client.get("/dashboard").text)
        for user in (student, self.other_student):
            result = self.client.post("/dashboard/assign", data=dict(student_id=user.id, room_id=self.room.id),
                                      follow_redirects=True)
            self.assertEqual(result.request.path, "/dashboard")
            self.assertNotIn(user.name, result.text)
        self.assertNotIn("waiting-students", result.text)
        self.assertEqual(self.room.occupants_count, 3)

    def test_waiting_students_capacity_and_access(self):
        self.assign_room()
        self.login(self.technician.email)
        self.assertNotIn("waiting-students", self.client.get("/dashboard").text)
        data = dict(student_id=self.other_student.id, room_id=self.room.id)
        self.assertEqual(self.client.post("/dashboard/assign", data=data).status_code, 403)
        self.client.post("/logout")
        self.login(self.manager.email)
        self.assertIn("Boş oda yok", self.client.get("/dashboard").text)
        self.client.post("/dashboard/assign", data=data)
        self.assertEqual(self.room.occupants_count, 1)

    def test_technician_management(self):
        self.login(self.manager.email)
        uid = self.technician.id
        path = f"/technicians/{uid}"
        page = self.client.get("/rooms").get_data(as_text=True)
        self.assertIn(path + "/edit", page)
        self.assertIn(path + "/delete", page)
        data = dict(name="Ada", email="ADA@example.test", skills="Water, Water, HVAC")
        self.client.post(path + "/edit", data=data)
        self.assertEqual(self.technician.email, "ada@example.test")
        self.assertEqual({s.name for s in self.technician.skills}, {"Water", "HVAC"})
        self.assertTrue(self.technician.check_password("password123"))
        self.client.post(path + "/edit", data=dict(data, email=self.student.email, name="Invalid"))
        self.assertEqual(self.technician.name, "Ada")
        self.client.post(path + "/edit", data=dict(data, skills="HVAC"))
        self.assertEqual([s.name for s in self.technician.skills], ["HVAC"])
        self.client.post(path + "/delete")
        self.assertIsNone(db.session.get(User, uid))

    def test_technician_records_protected(self):
        self.login(self.manager.email)
        issue = self.make_issue(status="closed", technician_id=self.technician.id)
        self.assertEqual(self.client.post(f"/technicians/{self.technician.id}/delete").status_code, 302)
        db.session.expire_all()
        self.assertEqual(issue.technician.email, "tech@example.test")
        for action in ("edit", "delete"):
            self.assertEqual(self.client.post(f"/technicians/{self.student.id}/{action}").status_code, 404)

    def test_room_history(self):
        self.login(self.manager.email)
        path = f"/rooms/{self.room.id}/history"
        self.assertIn(path, self.client.get("/rooms").get_data(as_text=True))
        self.assertEqual(self.client.get(path).status_code, 200)
        old = self.make_issue(status="closed", technician_id=self.technician.id)
        old.closed_at, old.resolution_minutes = old.created_at, 0
        self.make_issue(title="New problem")
        other = Room(building="B", number="101")
        db.session.add(other)
        db.session.commit()
        self.make_issue(room=other, title="Other room")
        html = self.client.get(path).get_data(as_text=True)
        self.assertLess(html.index("New problem"), html.index("Broken sink"))
        self.assertIn(f"/issues/{old.id}", html)
        self.assertIn("Tech", html)
        self.assertNotIn("Other room", html)

    def test_management_access(self):
        for user in (self.student, self.technician):
            self.login(user.email)
            self.assertEqual(self.client.get(f"/rooms/{self.room.id}/history").status_code, 403)
            for action in ("edit", "delete"):
                self.assertEqual(self.client.post(f"/technicians/{self.technician.id}/{action}").status_code, 403)
            self.client.post("/logout")

    def test_public_pages_and_turkish_shell_render(self):
        for path, expected in [
            ("/", "Öğrenci yurdu"),
            ("/login", "Giriş türünü seçin"),
            ("/register", "Öğrenci hesabı oluştur"),
        ]:
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertIn(b'<html lang="tr" dir="ltr">', response.data)
                self.assertIn(expected.encode(), response.data)
        css = self.client.get("/static/style.css")
        self.assertEqual(css.status_code, 200)
        self.assertIn(b"prefers-reduced-motion", css.data)
        css.close()
        self.assertEqual(self.client.get("/missing-page").status_code, 404)

    def test_language_switch_persists_and_sets_rtl_for_arabic(self):
        response = self.client.get("/language/en", headers={"Referer": "http://localhost/"})
        self.assertEqual(response.status_code, 302)
        english = self.client.get("/")
        self.assertIn(b'<html lang="en" dir="ltr">', english.data)
        self.assertIn(b"Your dorm request", english.data)
        self.assertIn(b"Room plan", english.data)

        response = self.client.get("/language/ar", headers={"Referer": "http://localhost/"})
        self.assertEqual(response.status_code, 302)
        arabic = self.client.get("/")
        self.assertIn(b'<html lang="ar" dir="rtl">', arabic.data)
        self.assertIn("السكن".encode(), arabic.data)
        self.assertIn(b"bootstrap.rtl.min.css", arabic.data)
        register = self.client.get("/register")
        self.assertIn("إنشاء حساب".encode(), register.data)
        self.assertNotIn(b"olu\xc5\x9ftur", register.data)

        self.assertEqual(self.client.get("/language/fr").status_code, 404)

    def test_historical_assignment_note_uses_selected_language(self):
        issue = self.make_issue(status="assigned", technician_id=self.technician.id)
        db.session.add(IssueStatusHistory(
            issue_id=issue.id,
            changed_by_id=self.manager.id,
            from_status="open",
            to_status="assigned",
            note=f"Şu teknisyene atandı: {self.technician.name}",
        ))
        db.session.commit()
        self.login("manager@example.test")
        with self.client.session_transaction() as session:
            session["language"] = "ar"

        response = self.client.get(f"/issues/{issue.id}")
        self.assertEqual(response.status_code, 200)
        self.assertIn(f"أُسند إلى الفني: {self.technician.name}".encode(), response.data)
        self.assertNotIn("Şu teknisyene atandı".encode(), response.data)

    def test_manager_and_technician_dashboards_render(self):
        self.login("manager@example.test")
        self.assertEqual(self.client.get("/dashboard").status_code, 200)
        self.assertIn("Odaları ve ekibi yönet".encode(), self.client.get("/dashboard").data)
        self.client.post("/logout")
        self.login("tech@example.test")
        self.assertEqual(self.client.get("/dashboard").status_code, 200)
        self.assertIn("İş listemi aç".encode(), self.client.get("/dashboard").data)

    def test_registration_login_and_role_access(self):
        response = self.client.post("/register", data={
            "name": "New Student", "email": "new@example.test", "password": "password123",
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.get("/dashboard").status_code, 200)
        self.client.post("/logout")
        self.login("student@example.test")
        self.assertEqual(self.client.get("/rooms").status_code, 403)

    def test_role_login_pages_enforce_account_role(self):
        chooser = self.client.get("/login")
        self.assertEqual(chooser.status_code, 200)
        for role in ("student", "technician", "manager"):
            with self.subTest(role=role):
                response = self.client.get(f"/login/{role}")
                self.assertEqual(response.status_code, 200)
                self.assertIn('name="email"'.encode(), response.data)
        mismatch = self.client.post("/login/student", data={
            "email": "manager@example.test", "password": "password123",
        })
        self.assertEqual(mismatch.status_code, 401)
        self.assertEqual(self.client.get("/dashboard").status_code, 302)
        self.assertEqual(self.client.post("/login/manager", data={
            "email": "manager@example.test", "password": "password123",
        }).status_code, 302)

    def test_pages_render_interactive_shell_with_keyboard_accessible_controls(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'src="/static/images/siirt-university-horizontal.png"', response.data)
        self.assertLess(response.data.index(b'class="university-logo"'), response.data.index(b'<strong>YurtTakip</strong>'))
        logo = self.client.get("/static/images/siirt-university-horizontal.png")
        self.assertEqual(logo.status_code, 200)
        self.assertEqual(logo.mimetype, "image/png")
        logo.close()
        self.assertIn(b"data-app-shell", response.data)
        self.assertIn(b'id="site-navigation"', response.data)
        self.assertIn(b'aria-controls="site-navigation"', response.data)
        self.assertIn(b'data-theme-toggle', response.data)
        self.assertIn(b'aria-pressed="false"', response.data)
        self.assertIn(b"/static/app.js", response.data)
        self.assertIn(b'data-flow-demo', response.data)
        self.assertIn(b'role="tablist"', response.data)
        self.assertIn(b'aria-live="polite"', response.data)

        script = self.client.get("/static/app.js")
        self.assertEqual(script.status_code, 200)
        self.assertIn(b"localStorage", script.data)
        self.assertIn(b"Escape", script.data)
        self.assertIn(b"ArrowRight", script.data)
        self.assertIn(b"textContent", script.data)
        self.assertIn(b'data-bs-dismiss="alert"', script.data)
        self.assertIn(b"closest('.alert')", script.data)
        script.close()

        self.make_issue()
        self.login("student@example.test")
        issue_list = self.client.get("/issues")
        self.assertIn('data-label="Talep"'.encode(), issue_list.data)
        self.assertIn('data-label="Durum"'.encode(), issue_list.data)

    def test_visual_system_has_soft_and_dark_themes_and_reduced_motion(self):
        response = self.client.get("/static/style.css")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"[data-theme=\"soft\"]", response.data)
        self.assertIn(b"[data-theme=\"night\"]", response.data)
        self.assertIn(b"prefers-reduced-motion", response.data)
        self.assertIn(b"--forest-panel", response.data)
        self.assertIn(b'[data-theme="night"] .page-shell :is', response.data)
        self.assertIn(b'[data-theme="night"] .page-shell .auth-layout', response.data)
        self.assertIn(b'[data-theme="night"] .page-shell .role-login-link strong', response.data)
        response.close()

    def test_student_rates_assigned_technician_after_issue_is_closed(self):
        open_issue = self.make_issue(technician_id=self.technician.id)
        closed_issue = self.make_issue(technician_id=self.technician.id, status="closed")
        self.login("student@example.test")

        self.assertEqual(self.client.post(f"/issues/{open_issue.id}/rating", data={"stars": "5"}).status_code, 302)
        self.assertIsNone(db.session.get(IssueRating, open_issue.id))
        detail = self.client.get(f"/issues/{closed_issue.id}")
        self.assertEqual(detail.status_code, 200)
        self.assertIn(b'name="stars"', detail.data)
        self.assertEqual(self.client.post(f"/issues/{closed_issue.id}/rating", data={"stars": "6"}).status_code, 302)
        self.assertIsNone(db.session.get(IssueRating, closed_issue.id))
        self.assertEqual(self.client.post(f"/issues/{closed_issue.id}/rating", data={
            "stars": "4", "comment": "x" * 1001,
        }).status_code, 302)
        self.assertIsNone(db.session.get(IssueRating, closed_issue.id))
        self.assertEqual(self.client.post(f"/issues/{closed_issue.id}/rating", data={
            "stars": "5", "comment": "Great work",
        }).status_code, 302)
        rating = db.session.get(IssueRating, closed_issue.id)
        self.assertEqual(rating.stars, 5)
        self.assertEqual(rating.technician_id, self.technician.id)
        self.assertEqual(rating.comment, "Great work")
        self.assertEqual(self.client.post(f"/issues/{closed_issue.id}/rating", data={"stars": "4"}).status_code, 302)
        db.session.refresh(rating)
        self.assertEqual(rating.stars, 5)

        self.client.post("/logout")
        self.login("other@example.test")
        self.assertEqual(self.client.post(f"/issues/{closed_issue.id}/rating", data={"stars": "3"}).status_code, 403)
        self.client.post("/logout")
        self.login("manager@example.test")
        report = self.client.get("/reports")
        self.assertEqual(report.status_code, 200)
        self.assertIn(b"5.0/5", report.data)
        self.assertIn("1 değerlendirme".encode(), report.data)

    def test_room_management_capacity_and_assignment_end(self):
        self.login("manager@example.test")
        self.assertEqual(self.client.post("/rooms/new", data={
            "building": "A Blok", "number": "101", "floor": 1, "capacity": 1,
        }).status_code, 302)
        self.assertEqual(Room.query.count(), 1)  # Duplicate room is rejected.
        self.assertEqual(self.client.post("/rooms/new", data={
            "building": "B Blok", "number": "201", "floor": 2, "capacity": 2,
        }).status_code, 302)
        spare_room = Room.query.filter_by(number="201").one()
        self.assertEqual(self.client.post(f"/rooms/{spare_room.id}/edit", data={
            "building": "B Blok", "number": "202", "floor": 2, "capacity": 2,
        }).status_code, 302)
        self.assertEqual(self.client.post(f"/rooms/{spare_room.id}/delete").status_code, 302)
        self.assertIsNone(db.session.get(Room, spare_room.id))
        response = self.client.post(f"/rooms/{self.room.id}/assign", data={"student_id": self.student.id})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(RoomAssignment.query.filter_by(end_date=None).count(), 1)
        self.assertEqual(self.client.post(f"/rooms/{self.room.id}/assign", data={"student_id": self.other_student.id}).status_code, 302)
        self.assertEqual(RoomAssignment.query.filter_by(end_date=None).count(), 1)  # Room is full.

    def test_manager_can_create_team_member_and_skill(self):
        self.login("manager@example.test")
        response = self.client.post("/team/new", data={
            "name": "Tech One", "email": "created-tech@example.test", "password": "password123",
            "role": "technician", "skills": "Electrical, Plumbing",
        })
        self.assertEqual(response.status_code, 302)
        created = User.query.filter_by(email="created-tech@example.test").one()
        self.assertEqual(created.role, "technician")
        self.assertEqual({skill.name for skill in created.skills}, {"Electrical", "Plumbing"})

    def test_manager_can_end_room_assignment(self):
        self.assign_room()
        assignment = RoomAssignment.query.filter_by(student_id=self.student.id).one()
        self.login("manager@example.test")
        response = self.client.post(f"/assignments/{assignment.id}/end")
        self.assertEqual(response.status_code, 302)
        db.session.refresh(assignment)
        self.assertIsNotNone(assignment.end_date)

    @patch("app.storage.HTTPSConnection")
    def test_private_cloud_photo(self, connection):
        self.assign_room()
        self.login(self.student.email)
        self.app.config.update(STORAGE_HOST="demo.supabase.co", SUPABASE_SECRET_KEY="sb_secret_fake")
        http = connection.return_value
        response = http.getresponse.return_value
        response.status = 200
        png = b"\x89PNG\r\n\x1a\n"
        response.read.return_value = png

        def upload():
            return self.client.post("/issues/new", data={
                "title": "Broken sink", "description": "Water is leaking under the sink.",
                "photo": (io.BytesIO(png), "sink.png"),
            })

        response.status = 503
        self.assertEqual(upload().status_code, 503)
        self.assertIsNone(Issue.query.first())
        response.status = 200
        self.assertEqual(upload().status_code, 302)
        issue = Issue.query.one()
        path = f"/issues/{issue.id}"
        self.assertFalse((self.upload_dir / issue.photo_filename).exists())
        self.assertEqual(http.request.call_args.args[0], "POST")
        self.assertEqual(http.request.call_args.kwargs["headers"]["apikey"], "sb_secret_fake")
        photo = self.client.get(path + "/photo")
        self.assertEqual(photo.data, png)
        self.assertIn("no-store", photo.headers["Cache-Control"])
        self.assertIn("/object/authenticated/", http.request.call_args.args[1])
        self.client.post("/logout")
        self.login(self.other_student.email)
        http.reset_mock()
        self.assertEqual(self.client.get(path + "/photo").status_code, 403)
        http.request.assert_not_called()
        self.client.post("/logout")
        self.login(self.student.email)
        self.assertEqual(self.client.post(path + "/delete").status_code, 302)
        self.assertEqual(http.request.call_args.args[0], "DELETE")
        self.assertIsNone(Issue.query.first())

    def test_student_issue_create_update_photo_and_ownership(self):
        self.assign_room()
        self.login("student@example.test")
        response = self.client.post("/issues/new", data={
            "title": "Broken sink", "description": "Water is leaking under the sink.",
            "photo": (io.BytesIO(b"\x89PNG\r\n\x1a\n"), "sink.png"),
        }, content_type="multipart/form-data")
        self.assertEqual(response.status_code, 302)
        issue = Issue.query.one()
        self.assertEqual(issue.status, "open")
        self.assertTrue((self.upload_dir / issue.photo_filename).is_file())
        photo_response = self.client.get(f"/issues/{issue.id}/photo")
        self.assertEqual(photo_response.status_code, 200)
        photo_response.close()
        self.assertEqual(self.client.get(f"/issues/{issue.id}/edit").status_code, 200)
        self.assertEqual(self.client.post(f"/issues/{issue.id}/edit", data={
            "title": "Updated sink", "description": "The leak is getting worse each day.",
        }).status_code, 302)
        self.client.post("/logout")
        self.login("other@example.test")
        self.assertEqual(self.client.get(f"/issues/{issue.id}").status_code, 403)
        self.assertEqual(self.client.get(f"/issues/{issue.id}/photo").status_code, 403)

    def test_skill_assignment_technician_workflow_and_report(self):
        skill = MaintenanceSkill(name="Plumbing")
        self.technician.skills.append(skill)
        db.session.add(skill)
        db.session.commit()
        issue = self.make_issue()
        self.login("manager@example.test")
        self.assertEqual(self.client.get("/rooms").status_code, 200)
        self.assertEqual(self.client.get("/reports").status_code, 200)
        response = self.client.post(f"/issues/{issue.id}/assign", data={
            "technician_id": self.technician.id, "skill_id": skill.id,
        })
        self.assertEqual(response.status_code, 302)
        self.client.post("/logout")
        self.login("tech@example.test")
        self.assertEqual(self.client.get(f"/issues/{issue.id}").status_code, 200)
        self.assertEqual(self.client.post(f"/issues/{issue.id}/status", data={"status": "in_progress"}).status_code, 302)
        self.assertEqual(self.client.post(f"/issues/{issue.id}/status", data={"status": "closed", "note": "Fixed"}).status_code, 302)
        db.session.refresh(issue)
        self.assertEqual(issue.status, "closed")
        self.assertIsNotNone(issue.closed_at)
        self.assertGreaterEqual(issue.resolution_minutes, 0)
        self.assertEqual(len(issue.history), 4)
        self.client.post("/logout")
        self.login("manager@example.test")
        report = self.client.get("/api/reports/technicians")
        self.assertEqual(report.status_code, 200)
        self.assertEqual(report.json[0]["closed"], 1)

    def test_rest_api_authorization_and_validation(self):
        self.assign_room()
        self.assertEqual(self.client.get("/api/issues").status_code, 401)
        self.login("student@example.test")
        self.assertEqual(self.client.post("/api/issues", json={"title": "bad", "description": "short"}).status_code, 400)
        created = self.client.post("/api/issues", json={
            "title": "Broken sink", "description": "Water is leaking under the sink.",
        })
        self.assertEqual(created.status_code, 201)
        issue_id = created.json["id"]
        self.assertEqual(self.client.get(f"/api/issues/{issue_id}").status_code, 200)
        self.assertEqual(self.client.get("/api/reports/technicians").status_code, 403)

    def test_rest_api_status_transition(self):
        issue = self.make_issue(technician_id=self.technician.id, status="assigned")
        self.login("tech@example.test")
        started = self.client.patch(f"/api/issues/{issue.id}/status", json={"status": "in_progress"})
        self.assertEqual(started.status_code, 200)
        closed = self.client.patch(f"/api/issues/{issue.id}/status", json={"status": "closed"})
        self.assertEqual(closed.status_code, 200)
        self.assertEqual(closed.json["status"], "closed")

    def test_csrf_rejects_missing_token(self):
        csrf_app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-secret-key",
            "UPLOAD_FOLDER": str(self.upload_dir),
        })
        csrf_client = csrf_app.test_client()
        response = csrf_client.post("/login", data={"email": "nobody@example.test", "password": "wrong"})
        self.assertEqual(response.status_code, 400)
        self.assertIn("Form güvenlik kontrolünden geçemedi".encode(), response.data)


if __name__ == "__main__":
    unittest.main()
