"""Basic tests:  python test_app.py"""
import unittest
import os, tempfile

import app as web
import model
from chatbot import chat


class Tests(unittest.TestCase):
    def test_emergency_overrides_model(self):
        r = model.assess(["chest_pain", "cough"], 30, 1, "mild")
        self.assertEqual(r["level"], "Emergency"); self.assertEqual(r["predictions"], [])

    def test_negation(self):
        self.assertEqual(model.extract_symptoms("I have fever but no cough"), ["fever"])

    def test_breathing_phrase(self):
        self.assertIn("breathlessness", model.extract_symptoms("I can't breathe properly"))

    def test_too_few_symptoms(self):
        self.assertEqual(model.assess(["cough"], 20, 1, "mild")["level"], "Need more information")

    def test_cold(self):
        r = model.assess(["runny_nose", "sneezing", "sore_throat"], 21, 1, "mild")
        self.assertEqual(r["predictions"][0]["name"], "Common Cold")

    def test_chat_full_flow(self):
        state = {}
        for msg in ["I have sneezing and a runny nose", "no", "2 days", "mild", "21"]:
            out = chat(msg, state); state = out["state"]
        self.assertEqual(out["result"]["level"], "Self-care and watch")

    def test_chat_emergency_phrases(self):
        for msg in ["my chest hurts", "weakness on one side", "I have a breathing problem"]:
            self.assertEqual(chat(msg, {})["result"]["level"], "Emergency", msg)

    def test_chat_crisis_support(self):
        self.assertIn("14416", chat("I want to die", {})["reply"])

    def test_chat_first_aid(self):
        self.assertIn("running water", chat("I burnt my hand", {})["reply"])
        self.assertNotIn("Minor burn", chat("burning urination", {})["reply"])

    def fresh_client(self, register=True, email="karthik@example.com", name="Karthik"):
        c = web.app.test_client()
        if register:
            c.post("/register", data={"name": name, "email": email, "password": "Health@2026", "confirm": "Health@2026"})
        return c

    def test_login_required_and_validation(self):
        web.DB = os.path.join(tempfile.mkdtemp(), "t.db"); web.init_db()
        c = self.fresh_client(register=False)
        self.assertEqual(c.get("/").status_code, 302)
        self.assertIn("/login", c.get("/bmi").headers["Location"])
        self.assertEqual(c.post("/api/chat", json={"message": "hi"}).status_code, 401)
        self.assertEqual(c.get("/login").status_code, 200)
        self.assertIn(b"at least 8", c.post("/register", data={"name": "Ab", "email": "a@b.co", "password": "short", "confirm": "short"}).data)
        self.assertIn(b"do not match", c.post("/register", data={"name": "Abc", "email": "a@b.co", "password": "longenough1", "confirm": "different1"}).data)
        self.fresh_client(register=True)
        self.assertIn(b"already exists", c.post("/register", data={"name": "X Y", "email": "KARTHIK@example.com", "password": "Health@2026", "confirm": "Health@2026"}).data)
        self.assertIn(b"Incorrect", c.post("/login", data={"email": "karthik@example.com", "password": "wrong"}).data)
        r = c.post("/login", data={"email": "karthik@example.com", "password": "Health@2026", "next": "//evil.com"})
        self.assertEqual(r.headers["Location"], "/")          # outside redirects are ignored
        self.assertEqual(c.get("/").status_code, 200)
        c.post("/logout"); self.assertEqual(c.get("/").status_code, 302)

    def test_lockout_after_five_failures(self):
        web.DB = os.path.join(tempfile.mkdtemp(), "t.db"); web.init_db(); web.FAILS.clear()
        self.fresh_client(); c = web.app.test_client()
        for _ in range(5): c.post("/login", data={"email": "karthik@example.com", "password": "bad"})
        self.assertIn(b"Too many", c.post("/login", data={"email": "karthik@example.com", "password": "Health@2026"}).data)
        web.FAILS.clear()

    def test_pages_and_features(self):
        web.DB = os.path.join(tempfile.mkdtemp(), "t.db"); web.init_db()
        c = self.fresh_client()
        for url in ["/", "/check", "/chat", "/bmi", "/exercise", "/diet", "/reminders", "/report", "/firstaid", "/history", "/insights"]:
            self.assertEqual(c.get(url).status_code, 200, url)
        self.assertIn(b"Hello, Karthik", c.get("/").data)
        self.assertIn(b"22.9", c.post("/bmi", data={"height": 175, "weight": 70, "age": 21}).data)
        self.assertIn(b"do not apply", c.post("/bmi", data={"height": 150, "weight": 45, "age": 12}).data)
        c.post("/reminders", data={"name": "Vitamin", "at": "09:00"})
        rid = c.get("/api/reminders").json[0]["id"]
        c.post(f"/reminders/{rid}/taken")
        self.assertTrue(c.get("/api/reminders").json[0]["taken"])
        c.post("/water")
        c.post("/api/assess", json={"age": 21, "days": 1, "severity": "mild", "symptoms": ["cough", "sneezing"]})
        self.assertEqual(c.get("/report").status_code, 200)

    def test_each_user_sees_only_own_data(self):
        web.DB = os.path.join(tempfile.mkdtemp(), "t.db"); web.init_db()
        a, b = self.fresh_client(), self.fresh_client(email="priya@example.com", name="Priya")
        a.post("/reminders", data={"name": "Private pill", "at": "08:00"})
        a.post("/api/assess", json={"age": 21, "days": 1, "severity": "mild", "symptoms": ["cough", "sneezing"]})
        rid = a.get("/api/reminders").json[0]["id"]
        self.assertEqual(b.get("/api/reminders").json, [])
        self.assertNotIn(b"Cough", b.get("/history").data)
        b.post(f"/reminders/{rid}/delete")                       # cannot delete someone else's reminder
        self.assertEqual(len(a.get("/api/reminders").json), 1)
        self.assertIn(b"Cough", a.get("/history").data)


if __name__ == "__main__":
    unittest.main()
