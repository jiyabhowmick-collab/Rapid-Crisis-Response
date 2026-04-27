from flask import Flask, render_template, request, redirect, jsonify
import sqlite3
import datetime

app = Flask(__name__)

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
    text = text.lower()
    if "fire" in text or "accident" in text or "emergency" in text:
        return "HIGH"
    elif "help" in text:
        return "MEDIUM"
    else:
        return "LOW"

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

if __name__ == "__main__":
    app.run(debug=True)