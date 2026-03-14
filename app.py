
from flask import Flask, render_template, request, redirect, session, send_file
import sqlite3, random, csv, io

app = Flask(__name__)
app.secret_key = "destiny_fountain_secret"

DB = "database.db"

def db():
    return sqlite3.connect(DB)

def init_db():
    conn = db()
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        username TEXT,
        password TEXT,
        role TEXT,
        class TEXT
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS subjects(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        class TEXT
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS questions(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        subject_id INTEGER,
        question TEXT,
        a TEXT,b TEXT,c TEXT,d TEXT,
        answer TEXT
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS results(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        class TEXT,
        subject TEXT,
        score INTEGER,
        total INTEGER,
        percent INTEGER
    )''')

    conn.commit()
    conn.close()

init_db()

@app.route("/")
def home():
    return render_template("login.html")

@app.route("/signup", methods=["GET","POST"])
def signup():
    if request.method == "POST":
        name = request.form["name"]
        username = request.form["username"]
        password = request.form["password"]
        role = request.form["role"]
        class_name = request.form.get("class")

        conn = db()
        conn.execute("INSERT INTO users(name,username,password,role,class) VALUES(?,?,?,?,?)",
                     (name,username,password,role,class_name))
        conn.commit()
        conn.close()

        return redirect("/")
    return render_template("signup.html")

@app.route("/login", methods=["POST"])
def login():
    username = request.form["username"]
    password = request.form["password"]

    conn = db()
    user = conn.execute("SELECT * FROM users WHERE username=? AND password=?",
                        (username,password)).fetchone()
    conn.close()

    if user:
        session["name"] = user[1]
        session["role"] = user[4]
        session["class"] = user[5]
        return redirect("/dashboard")

    return "Login Failed"

@app.route("/dashboard")
def dashboard():
    if "name" not in session:
        return redirect("/")

    conn = db()
    subjects = conn.execute("SELECT * FROM subjects").fetchall()
    conn.close()

    return render_template("dashboard.html",
                           name=session["name"],
                           role=session["role"],
                           subjects=subjects)

@app.route("/add_subject", methods=["POST"])
def add_subject():
    name = request.form["name"]
    class_name = request.form["class"]

    conn = db()
    conn.execute("INSERT INTO subjects(name,class) VALUES(?,?)",(name,class_name))
    conn.commit()
    conn.close()

    return redirect("/dashboard")

@app.route("/add_question", methods=["POST"])
def add_question():
    subject = request.form["subject"]
    q = request.form["question"]
    a = request.form["a"]
    b = request.form["b"]
    c = request.form["c"]
    d = request.form["d"]
    ans = request.form["answer"]

    conn = db()
    conn.execute("INSERT INTO questions(subject_id,question,a,b,c,d,answer) VALUES(?,?,?,?,?,?,?)",
                 (subject,q,a,b,c,d,ans))
    conn.commit()
    conn.close()

    return redirect("/dashboard")

@app.route("/upload_csv", methods=["POST"])
def upload_csv():
    subject = request.form["subject"]
    file = request.files["file"]

    stream = io.StringIO(file.stream.read().decode("UTF8"), newline=None)
    reader = csv.reader(stream)

    conn = db()

    for row in reader:
        if len(row) >= 6:
            conn.execute(
                "INSERT INTO questions(subject_id,question,a,b,c,d,answer) VALUES(?,?,?,?,?,?,?)",
                (subject,row[0],row[1],row[2],row[3],row[4],row[5])
            )

    conn.commit()
    conn.close()

    return redirect("/dashboard")

@app.route("/exam/<int:subject_id>")
def exam(subject_id):

    conn = db()

    subject = conn.execute("SELECT name FROM subjects WHERE id=?",(subject_id,)).fetchone()

    questions = conn.execute("SELECT * FROM questions WHERE subject_id=?",
                             (subject_id,)).fetchall()

    conn.close()

    questions = list(questions)
    random.shuffle(questions)

    return render_template("exam.html",questions=questions,subject=subject[0])

@app.route("/submit/<subject>", methods=["POST"])
def submit(subject):

    conn = db()
    score = 0
    total = 0

    for key,val in request.form.items():
        qid = key.replace("q","")
        q = conn.execute("SELECT answer FROM questions WHERE id=?",(qid,)).fetchone()

        if q:
            total += 1
            if val == q[0]:
                score += 1

    percent = 0
    if total > 0:
        percent = round(score/total*100)

    conn.execute("INSERT INTO results(name,class,subject,score,total,percent) VALUES(?,?,?,?,?,?)",
                 (session["name"],session["class"],subject,score,total,percent))

    conn.commit()
    conn.close()

    return render_template("result.html",score=score,total=total,percent=percent)

@app.route("/results")
def results():
    conn = db()
    results = conn.execute("SELECT * FROM results").fetchall()
    conn.close()
    return render_template("results.html",results=results)

@app.route("/export_results")
def export_results():
    conn = db()
    rows = conn.execute("SELECT name,class,subject,score,total,percent FROM results").fetchall()
    conn.close()

    si = io.StringIO()
    cw = csv.writer(si)
    cw.writerow(["Name","Class","Subject","Score","Total","Percent"])

    for r in rows:
        cw.writerow(r)

    output = io.BytesIO()
    output.write(si.getvalue().encode())
    output.seek(0)

    return send_file(output, download_name="results.csv", as_attachment=True)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    app.run()
