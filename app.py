"""AI Health Assistant - run with:  python app.py   then open http://127.0.0.1:5000"""
import json, os, re, secrets, sqlite3, time
from contextlib import closing
from datetime import date, datetime, timedelta

from flask import Flask, g, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

import knowledge
import model
from chatbot import chat

app = Flask(__name__)
DATA = os.path.join(model.BASE, "data")
os.makedirs(DATA, exist_ok=True)
DB = os.path.join(DATA, "history.db")


def load_secret():
    """Secret key for signing login cookies; created once per installation."""
    path = os.path.join(DATA, "secret.key")
    if not os.path.exists(path):
        with open(path, "w") as f:
            f.write(secrets.token_hex(32))
    with open(path) as f:
        return f.read().strip()


app.secret_key = os.environ.get("SECRET_KEY") or load_secret()
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                  PERMANENT_SESSION_LIFETIME=timedelta(days=7))


def query(sql, args=()):
    with closing(sqlite3.connect(DB)) as con, con:
        return con.execute(sql, args).fetchall()


def init_db():
    if query("PRAGMA table_info(water)") and "user_id" not in [r[1] for r in query("PRAGMA table_info(water)")]:
        query("ALTER TABLE water RENAME TO water_old")          # data from the version without accounts
    query("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT, email TEXT UNIQUE, pw TEXT, created TEXT)")
    query("CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY, user_id INTEGER, time TEXT, age INTEGER, symptoms TEXT, result TEXT, level TEXT, color TEXT)")
    query("CREATE TABLE IF NOT EXISTS bmi(id INTEGER PRIMARY KEY, user_id INTEGER, day TEXT, value REAL)")
    query("CREATE TABLE IF NOT EXISTS reminders(id INTEGER PRIMARY KEY, user_id INTEGER, name TEXT, at TEXT, note TEXT)")
    query("CREATE TABLE IF NOT EXISTS taken(reminder INTEGER, day TEXT, UNIQUE(reminder, day))")
    query("CREATE TABLE IF NOT EXISTS water(user_id INTEGER, day TEXT, glasses INTEGER, PRIMARY KEY(user_id, day))")
    for table in ("history", "bmi", "reminders"):
        if "user_id" not in [r[1] for r in query(f"PRAGMA table_info({table})")]:
            query(f"ALTER TABLE {table} ADD COLUMN user_id INTEGER")


init_db()


# ---------- accounts and login ----------
PUBLIC = {"login", "register", "static"}
FAILS = {}  # email -> (failed attempts, locked until)
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@app.before_request
def guard():
    g.user = None
    uid = session.get("uid")
    if uid:
        row = query("SELECT id, name FROM users WHERE id=?", (uid,))
        if row:
            g.user = {"id": row[0][0], "name": row[0][1]}
        else:
            session.clear()
    if g.user is None and request.endpoint not in PUBLIC:
        if request.path.startswith("/api/"):
            return jsonify(error="Please log in."), 401
        return redirect(url_for("login", next=request.path))


@app.context_processor
def inject_user():
    return {"user": g.get("user")}


def safe_next(target):
    """Only allow redirects to pages inside this site."""
    return target if target and target.startswith("/") and not target.startswith("//") and "\\" not in target else "/"


def start_session(uid):
    session.clear()
    session["uid"] = uid
    session.permanent = True


@app.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect("/")
    error, email, nxt = None, "", safe_next(request.values.get("next"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()[:120]
        tries, until = FAILS.get(email, (0, 0))
        if tries >= 5 and time.time() > until:
            tries = 0
        if tries >= 5:
            error = "Too many failed attempts. Please wait a minute and try again."
        else:
            row = query("SELECT id, pw FROM users WHERE email=?", (email,))
            if row and check_password_hash(row[0][1], request.form.get("password", "")):
                FAILS.pop(email, None)
                start_session(row[0][0])
                return redirect(nxt)
            FAILS[email] = (tries + 1, time.time() + 60)
            error = "Incorrect email or password."
    return render_template("login.html", error=error, email=email, next=nxt)


@app.route("/register", methods=["GET", "POST"])
def register():
    if g.user:
        return redirect("/")
    error, form = None, request.form
    if request.method == "POST":
        name, email = form.get("name", "").strip(), form.get("email", "").strip().lower()
        password = form.get("password", "")
        if not 2 <= len(name) <= 40:
            error = "Enter your name (2 to 40 characters)."
        elif not EMAIL.match(email) or len(email) > 120:
            error = "Enter a valid email address."
        elif len(password) < 8:
            error = "Password must have at least 8 characters."
        elif password != form.get("confirm", ""):
            error = "The two passwords do not match."
        elif query("SELECT 1 FROM users WHERE email=?", (email,)):
            error = "An account with this email already exists. Please log in."
        else:
            query("INSERT INTO users(name,email,pw,created) VALUES(?,?,?,?)",
                  (name, email, generate_password_hash(password), datetime.now().isoformat(timespec="seconds")))
            start_session(query("SELECT id FROM users WHERE email=?", (email,))[0][0])
            return redirect("/")
    return render_template("register.html", error=error, form=form)


@app.post("/logout")
def logout():
    session.clear()
    return redirect("/login")


# ---------- helpers ----------
def page(template, name, **kw):
    return render_template(template, page=name, **kw)


def today():
    return date.today().isoformat()


def water_today():
    row = query("SELECT glasses FROM water WHERE user_id=? AND day=?", (g.user["id"], today()))
    return row[0][0] if row else 0


def reminder_list():
    rows = query("SELECT r.id, r.name, r.at, r.note, t.day IS NOT NULL FROM reminders r "
                 "LEFT JOIN taken t ON t.reminder=r.id AND t.day=? WHERE r.user_id=? ORDER BY r.at", (today(), g.user["id"]))
    return [dict(zip(("id", "name", "at", "note", "taken"), r)) for r in rows]


# ---------- pages ----------
@app.get("/")
def home():
    return page("home.html", "home", tip=knowledge.TIPS[date.today().toordinal() % len(knowledge.TIPS)],
                water=water_today(), reminders=reminder_list(),
                checks=query("SELECT COUNT(*) FROM history WHERE user_id=?", (g.user["id"],))[0][0])


@app.get("/check")
def check():
    return page("check.html", "check", groups=model.GROUPS, emergency=list(model.EMERGENCY))


@app.get("/chat")
def chat_page():
    return page("chat.html", "chat")


@app.route("/bmi", methods=["GET", "POST"])
def bmi():
    result = error = None
    if request.method == "POST":
        try:
            h, w, age = float(request.form["height"]), float(request.form["weight"]), int(request.form["age"])
            assert 80 <= h <= 250 and 20 <= w <= 300 and 2 <= age <= 120
        except (KeyError, ValueError, AssertionError):
            error = "Enter height 80-250 cm, weight 20-300 kg and age 2-120."
        else:
            value = round(w / (h / 100) ** 2, 1)
            if age < 18:
                result = {"value": value, "label": "Adult categories do not apply under 18. A doctor can check your growth chart.", "color": "grey", "pos": None}
            else:
                label, color = (("Underweight", "yellow") if value < 18.5 else ("Normal range", "green") if value < 25
                                else ("Overweight", "yellow") if value < 30 else ("Obesity range", "orange"))
                result = {"value": value, "label": label, "color": color, "pos": min(max((value - 15) / 20 * 100, 0), 100)}
                query("INSERT INTO bmi(user_id,day,value) VALUES(?,?,?)", (g.user["id"], today(), value))
    return page("bmi.html", "bmi", result=result, error=error, form=request.form)


@app.get("/exercise")
def exercise():
    return page("exercise.html", "exercise", plans=knowledge.EXERCISE)


@app.get("/diet")
def diet():
    goal, food = request.args.get("goal", "Balanced"), request.args.get("food", "veg")
    goal = goal if goal in knowledge.DIET else "Balanced"
    food = food if food in ("veg", "nonveg") else "veg"
    meals = zip([("🌅", "Breakfast"), ("🍛", "Lunch"), ("☕", "Snack"), ("🌙", "Dinner")], knowledge.DIET[goal][food])
    return page("diet.html", "diet", goals=knowledge.DIET, goal=goal, food=food, meals=list(meals))


@app.route("/reminders", methods=["GET", "POST"])
def reminders():
    if request.method == "POST":
        name, at = request.form.get("name", "").strip()[:60], request.form.get("at", "")
        if name and re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", at):
            query("INSERT INTO reminders(user_id,name,at,note) VALUES(?,?,?,?)",
                  (g.user["id"], name, at, request.form.get("note", "").strip()[:100]))
        return redirect("/reminders")
    return page("reminders.html", "reminders", reminders=reminder_list())


@app.post("/reminders/<int:rid>/<action>")
def reminder_action(rid, action):
    if query("SELECT 1 FROM reminders WHERE id=? AND user_id=?", (rid, g.user["id"])):  # only your own reminders
        if action == "taken":
            query("INSERT OR IGNORE INTO taken VALUES(?,?)", (rid, today()))
        elif action == "delete":
            query("DELETE FROM reminders WHERE id=?", (rid,))
    return redirect("/reminders")


@app.get("/api/reminders")
def reminders_api():
    return jsonify(reminder_list())


@app.post("/water")
def water():
    query("INSERT INTO water VALUES(?,?,1) ON CONFLICT(user_id,day) DO UPDATE SET glasses=MIN(glasses+1,30)",
          (g.user["id"], today()))
    return redirect("/report" if "report" in (request.referrer or "") else "/")


@app.get("/report")
def report():
    uid = g.user["id"]
    days = [date.today() - timedelta(i) for i in range(6, -1, -1)]
    start = days[0].isoformat()
    water = dict(query("SELECT day, glasses FROM water WHERE user_id=? AND day>=?", (uid, start)))
    checks = []
    for time_, result, level, color in query("SELECT time, result, level, color FROM history WHERE user_id=? ORDER BY id DESC", (uid,)):
        if datetime.strptime(time_, "%d %b %Y, %I:%M %p").date() >= days[0]:
            checks.append((time_, result, level, color))
    last = query("SELECT value FROM bmi WHERE user_id=? ORDER BY id DESC LIMIT 1", (uid,))
    taken = query("SELECT COUNT(*) FROM taken t JOIN reminders r ON r.id=t.reminder WHERE r.user_id=? AND t.day>=?", (uid, start))[0][0]
    return page("report.html", "report", checks=checks, bmi=last[0][0] if last else "-", taken=taken,
                total_water=sum(water.values()), today_water=water_today(),
                bars=[(d.strftime("%a"), water.get(d.isoformat(), 0)) for d in days])


@app.get("/firstaid")
def firstaid():
    return page("firstaid.html", "firstaid", items=knowledge.FIRST_AID)


@app.get("/history")
def history():
    rows = [(r[0], r[1], r[2], ", ".join(json.loads(r[3])), r[4], r[5], r[6])
            for r in query("SELECT id,time,age,symptoms,result,level,color FROM history WHERE user_id=? ORDER BY id DESC LIMIT 50", (g.user["id"],))]
    return page("history.html", "history", rows=rows)


@app.post("/history/clear")
def clear():
    query("DELETE FROM history WHERE user_id=?", (g.user["id"],))
    return redirect("/history")


@app.get("/insights")
def insights():
    return page("insights.html", "insights", scores=model.SCORES, best=model.MODEL_NAME,
                n_sym=len(model.SYMPTOMS), n_con=len(model.CONDITIONS), n_rows=len(model.CONDITIONS) * 300)


# ---------- assessment API ----------
def save(r, age):
    if r["symptoms"]:
        top = r["predictions"][0]["name"] if r["predictions"] else "-"
        query("INSERT INTO history(user_id,time,age,symptoms,result,level,color) VALUES(?,?,?,?,?,?,?)",
              (g.user["id"], datetime.now().strftime("%d %b %Y, %I:%M %p"), age, json.dumps(r["symptoms"]), top, r["level"], r["color"]))


@app.post("/api/assess")
def assess():
    d = request.get_json(silent=True) or {}
    try:
        age, days = int(d.get("age")), int(d.get("days"))
        assert 0 <= age <= 120 and 0 <= days <= 365
    except (TypeError, ValueError, AssertionError):
        return jsonify(error="Enter a valid age (0-120) and number of days (0-365)."), 400
    symptoms = list(d.get("symptoms") or []) + model.extract_symptoms(str(d.get("text") or ""))
    r = model.assess(symptoms, age, days, d.get("severity", "mild"))
    save(r, age)
    return jsonify(r)


@app.post("/api/chat")
def chat_api():
    d = request.get_json(silent=True) or {}
    out = chat(str(d.get("message") or ""), d.get("state"))
    if out["result"]:
        age = re.search(r"\d+", str(d.get("message")))
        save(out["result"], int(age[0]) if age and not out["result"]["alerts"] else None)
    return jsonify(out)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
