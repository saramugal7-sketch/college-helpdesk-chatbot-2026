import os
import re
import sqlite3
from datetime import datetime, timezone
from functools import wraps

from flask import Flask, flash, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "instance", "college_helpdesk.db")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-this-secret")
app.config["MAX_CONTENT_LENGTH"] = 1 * 1024 * 1024


def get_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with get_db() as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS faqs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                keywords TEXT NOT NULL,
                active INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS chats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_message TEXT NOT NULL,
                bot_reply TEXT NOT NULL,
                matched_faq_id INTEGER,
                created_at TEXT NOT NULL,
                FOREIGN KEY(matched_faq_id) REFERENCES faqs(id) ON DELETE SET NULL
            );
            CREATE TABLE IF NOT EXISTS support_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_name TEXT NOT NULL,
                email TEXT NOT NULL,
                question TEXT NOT NULL,
                created_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Open'
            );
            CREATE TABLE IF NOT EXISTS admins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            );
        """)
        count = db.execute("SELECT COUNT(*) FROM faqs").fetchone()[0]
        if count == 0:
            seed = [
                ("Admissions", "How can I apply for admission?", "Please visit the official college admission portal and check the latest eligibility criteria, application dates and required documents. Replace this sample answer with your college's verified process.", "admission,apply,application,eligibility,documents"),
                ("Courses", "Which courses are offered?", "Please check the official college prospectus for the current list of programmes and departments. Add your verified course list here.", "course,courses,programme,program,department,branch"),
                ("Fees", "How can I pay my college fees?", "Check the latest fee notice or student portal for approved payment methods. Never pay through unofficial links. Add your college accounts office details here.", "fee,fees,payment,pay,tuition,receipt"),
                ("Exams", "Where can I find the exam timetable?", "Exam timetables are published by the college or university examination section. Check the official student portal and notice board.", "exam,examination,timetable,time table,schedule,result"),
                ("Scholarships", "Are scholarships available?", "Scholarship eligibility and deadlines vary. Contact the college scholarship desk and check official government scholarship portals for current schemes.", "scholarship,financial aid,grant,loan"),
                ("Library", "What are the library timings?", "Please add the library's confirmed opening days and timings here.", "library,book,reading,hours,timing"),
                ("Contact", "How can I contact the college?", "Please add your college's verified phone number, official email address and office hours here.", "contact,phone,email,address,office,location")
            ]
            db.executemany(
                "INSERT INTO faqs(category, question, answer, keywords) VALUES (?, ?, ?, ?)",
                seed
            )
        admin_count = db.execute("SELECT COUNT(*) FROM admins").fetchone()[0]
        if admin_count == 0:
            username = os.environ.get("ADMIN_USERNAME", "admin")
            password = os.environ.get("ADMIN_PASSWORD", "ChangeMe123!")
            db.execute(
                "INSERT INTO admins(username, password_hash) VALUES (?, ?)",
                (username, generate_password_hash(password))
            )


# Ensure database tables and starter FAQs exist for both local and WSGI deployment.
init_db()


def normalize(value):
    return re.sub(r"[^a-z0-9\s]", " ", value.lower()).split()


def find_answer(message):
    words = set(normalize(message))
    if not words:
        return None

    with get_db() as db:
        rows = db.execute("SELECT * FROM faqs WHERE active = 1").fetchall()

    best_row = None
    best_score = 0
    for row in rows:
        terms = set(normalize(row["keywords"] + " " + row["question"]))
        score = len(words.intersection(terms))
        # Give a small bonus when a full keyword phrase occurs in the message.
        for keyword in row["keywords"].split(","):
            phrase = keyword.strip().lower()
            if len(phrase.split()) > 1 and phrase in message.lower():
                score += 2
        if score > best_score:
            best_score, best_row = score, row

    return best_row if best_score >= 1 else None


def log_chat(user_message, reply, faq_id=None):
    with get_db() as db:
        db.execute(
            "INSERT INTO chats(user_message, bot_reply, matched_faq_id, created_at) VALUES (?, ?, ?, ?)",
            (user_message, reply, faq_id, datetime.now(timezone.utc).isoformat())
        )


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin_id"):
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)
    return wrapped


@app.route("/")
def index():
    return render_template("index.html")


@app.post("/api/chat")
def chat_api():
    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()
    if not message:
        return jsonify({"error": "Please enter a question."}), 400
    if len(message) > 500:
        return jsonify({"error": "Please keep your question under 500 characters."}), 400

    lowered = message.lower()
    if any(word in lowered for word in ["hello", "hi", "hey", "good morning", "good evening"]):
        reply = "Hello! Welcome to the College Helpdesk. Ask me about admissions, courses, fees, exams, scholarships or library services."
        matched = None
    elif "thank" in lowered:
        reply = "You're welcome! I'm happy to help."
        matched = None
    else:
        matched = find_answer(message)
        if matched:
            reply = matched["answer"]
        else:
            reply = "I couldn't find a verified answer to that question. Please submit it through Contact Support or contact your college office."
    log_chat(message, reply, matched["id"] if matched else None)
    return jsonify({"reply": reply, "category": matched["category"] if matched else None})


@app.post("/api/support")
def support_api():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip()
    question = str(data.get("question", "")).strip()
    if not name or not email or not question:
        return jsonify({"error": "Please complete all fields."}), 400
    if len(name) > 80 or len(email) > 120 or len(question) > 1000:
        return jsonify({"error": "One or more fields are too long."}), 400
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return jsonify({"error": "Please enter a valid email address."}), 400
    with get_db() as db:
        db.execute(
            "INSERT INTO support_requests(student_name, email, question, created_at) VALUES (?, ?, ?, ?)",
            (name, email, question, datetime.now(timezone.utc).isoformat())
        )
    return jsonify({"message": "Your question has been submitted. The college support team can follow up using the email you provided."})


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        with get_db() as db:
            admin = db.execute("SELECT * FROM admins WHERE username = ?", (username,)).fetchone()
        if admin and check_password_hash(admin["password_hash"], password):
            session.clear()
            session["admin_id"] = admin["id"]
            session["admin_username"] = admin["username"]
            return redirect(url_for("admin_dashboard"))
        flash("Incorrect username or password.", "error")
    return render_template("login.html")


@app.post("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("admin_login"))


@app.route("/admin")
@admin_required
def admin_dashboard():
    with get_db() as db:
        faqs = db.execute("SELECT * FROM faqs ORDER BY category, question").fetchall()
        requests_list = db.execute("SELECT * FROM support_requests ORDER BY id DESC LIMIT 50").fetchall()
        chat_count = db.execute("SELECT COUNT(*) FROM chats").fetchone()[0]
    return render_template("admin.html", faqs=faqs, requests_list=requests_list, chat_count=chat_count)


@app.post("/admin/faq")
@admin_required
def add_faq():
    category = request.form.get("category", "").strip()
    question = request.form.get("question", "").strip()
    answer = request.form.get("answer", "").strip()
    keywords = request.form.get("keywords", "").strip()
    if not all([category, question, answer, keywords]):
        flash("Please complete every FAQ field.", "error")
    elif max(map(len, [category, question, answer, keywords])) > 2000:
        flash("A field is too long.", "error")
    else:
        with get_db() as db:
            db.execute(
                "INSERT INTO faqs(category, question, answer, keywords) VALUES (?, ?, ?, ?)",
                (category, question, answer, keywords)
            )
        flash("FAQ added successfully.", "success")
    return redirect(url_for("admin_dashboard"))


@app.post("/admin/faq/<int:faq_id>/delete")
@admin_required
def delete_faq(faq_id):
    with get_db() as db:
        db.execute("DELETE FROM faqs WHERE id = ?", (faq_id,))
    flash("FAQ deleted.", "success")
    return redirect(url_for("admin_dashboard"))


@app.post("/admin/faq/<int:faq_id>/toggle")
@admin_required
def toggle_faq(faq_id):
    with get_db() as db:
        db.execute("UPDATE faqs SET active = CASE active WHEN 1 THEN 0 ELSE 1 END WHERE id = ?", (faq_id,))
    flash("FAQ status updated.", "success")
    return redirect(url_for("admin_dashboard"))


@app.errorhandler(413)
def too_large(_error):
    return jsonify({"error": "Request is too large."}), 413


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
