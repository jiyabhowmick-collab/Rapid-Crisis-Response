from flask import Flask, render_template, request, redirect, jsonify
import sqlite3
import datetime
import google.generativeai as genai
import os
from dotenv import load_dotenv
app = Flask(__name__)
load_dotenv()

genai.configure(
    api_key=os.getenv("GEMINI_API_KEY")
)

model = genai.GenerativeModel("gemini-1.5-flash")
# ---------- DB ----------
def init_db():
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS reports (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        description TEXT,
        location TEXT,
        priority TEXT,
        status TEXT,
        time TEXT
    )
    """)
    conn.commit()
    conn.close()

init_db()

# ---------- PRIORITY LOGIC ----------
def get_priority(text):
    response = model.generate_content(f"Classify the following report as HIGH, MEDIUM, or LOW priority: {text}")
    return response.text.strip()

# ---------- ROUTES ----------
@app.route("/")
def home():
    return render_template("index.html")

@app.route("/report", methods=["GET", "POST"])
def report():
    if request.method == "POST":
        description = request.form["description"]
        location = request.form["location"]

        priority = get_priority(description)

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()
        cursor.execute("""
        INSERT INTO reports (description, location, priority, status, time)
        VALUES (?, ?, ?, ?, ?)
        """, (description, location, priority, "Pending",
              datetime.datetime.now().strftime("%H:%M:%S")))
        conn.commit()
        conn.close()

        return redirect("/dashboard")

    return render_template("report.html")

@app.route("/dashboard")
def dashboard():
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM reports ORDER BY id DESC")
    data = cursor.fetchall()
    conn.close()
    return render_template("dashboard.html", reports=data)

@app.route("/resolve/<int:id>")
def resolve(id):
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE reports SET status='Resolved' WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect("/dashboard")

@app.route("/stats")
def stats():
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM reports")
    total = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM reports WHERE priority='HIGH'")
    high = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM reports WHERE status='Resolved'")
    resolved = cursor.fetchone()[0]

    conn.close()

    return jsonify({
        "total": total,
        "high": high,
        "resolved": resolved
    })
@app.route("/ai_advice", methods=["POST"])
def ai_advice():

    description = request.form["description"]

    prompt = f"""
    You are an emergency response expert.

    Incident:
    {description}

    Give:

    1. Risk Level
    2. Immediate Actions
    3. Safety Advice
    4. Emergency Services To Contact

    Keep it practical.
    """

    response = model.generate_content(prompt)

    return jsonify({
        "advice": response.text
    })
if __name__ == "__main__":
    app.run(debug=True)