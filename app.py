import os
import sqlite3
import pdfplumber
import matplotlib
matplotlib.use('Agg')

import matplotlib.pyplot as plt
from datetime import datetime
from flask import Flask, render_template, request

app = Flask(__name__)

# ---------------- FOLDERS ----------------
UPLOAD_FOLDER = "resumes"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

if not os.path.exists("static"):
    os.makedirs("static")

# ---------------- DATABASE ----------------
conn = sqlite3.connect("history.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    resume_name TEXT,
    score TEXT,
    created_at TEXT
)
""")
conn.commit()

# ---------------- HOME ----------------
@app.route("/", methods=["GET", "POST"])
def home():

    score = ""
    matched_skills = []
    missing_skills = []
    suggestions = []
    error = ""

    resume_text = ""   # ✅ FIX IMPORTANT

    skills = ["python", "flask", "sql", "java", "html", "css", "git", "mysql", "javascript"]

    if request.method == "POST":

        job_desc = request.form.get("job_desc", "").lower()
        resume = request.files.get("resume")

        if resume and resume.filename:

            filepath = os.path.join(app.config["UPLOAD_FOLDER"], resume.filename)
            resume.save(filepath)

            try:
                with pdfplumber.open(filepath) as pdf:
                    for page in pdf.pages:
                        text = page.extract_text()
                        if text:
                            resume_text += text.lower()
            except:
                error = "Invalid PDF file"

        # ---------------- SKILL CHECK ----------------
        for skill in skills:
            if skill in resume_text:
                matched_skills.append(skill)
            else:
                missing_skills.append(skill)
                suggestions.append("👉 Improve skill: " + skill)

        total = len(skills)

        if total > 0:
            score = str(round((len(matched_skills) / total) * 100, 2)) + "%"
        else:
            score = "0%"

        # ---------------- SAVE HISTORY ----------------
        if resume and resume.filename:
            cursor.execute(
                "INSERT INTO history (resume_name, score, created_at) VALUES (?, ?, ?)",
                (resume.filename, score, datetime.now().strftime("%Y-%m-%d %H:%M"))
            )
            conn.commit()

    return render_template(
        "index.html",
        score=score,
        matched_skills=matched_skills,
        missing_skills=missing_skills,
        suggestions=suggestions,
        error=error
    )

# ---------------- HISTORY ----------------
@app.route("/history")
def history():

    conn = sqlite3.connect("history.db")
    cursor = conn.cursor()

    cursor.execute("SELECT resume_name, score, created_at FROM history ORDER BY id DESC")
    data = cursor.fetchall()

    conn.close()

    return render_template("history.html", data=data)

# ---------------- GRAPH ----------------
@app.route("/graph")
def graph():

    labels = ["Matched", "Missing"]
    values = [3, 2]

    plt.figure(figsize=(4, 4))
    plt.bar(labels, values, color=["green", "red"])
    plt.title("ATS Skill Analysis")

    path = "static/graph.png"
    plt.savefig(path)
    plt.close()

    return render_template("graph.html", graph=path)

# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run(debug=True)