from flask import Flask, render_template, request, redirect, session, url_for
import sqlite3

app = Flask(__name__)
app.secret_key = "supersecretkey"

# ---------------- DATABASE ----------------
def get_db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    db = get_db()
    cursor = db.cursor()

    cursor.execute('''CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT,
        role TEXT,
        approved INTEGER DEFAULT 0
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS tasks(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        description TEXT,
        assigned_to INTEGER
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS reports(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        content TEXT
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS chat(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        message TEXT
    )''')

    # Create default admin
    admin = cursor.execute("SELECT * FROM users WHERE role='admin'").fetchone()
    if not admin:
        cursor.execute("INSERT INTO users(username,password,role,approved) VALUES(?,?,?,?)",
                       ("admin", "admin", "admin", 1))

    db.commit()
    db.close()

init_db()

# ---------------- HOME ----------------
@app.route('/')
def home():
    return redirect('/login')

# ---------------- REGISTER ----------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        try:
            db = get_db()
            db.execute("INSERT INTO users(username,password,role) VALUES(?,?,?)",
                       (username, password, 'worker'))
            db.commit()
            db.close()
            return "Registered! Wait for admin approval."
        except:
            return "Username already exists!"

    return render_template('register.html')

# ---------------- LOGIN ----------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username=? AND password=?",
                          (request.form['username'], request.form['password'])).fetchone()
        db.close()

        if user:
            if user['role'] == 'worker' and user['approved'] == 0:
                return "Wait for admin approval!"

            session['user_id'] = user['id']
            session['role'] = user['role']

            if user['role'] == 'admin':
                return redirect('/admin')
            else:
                return redirect('/dashboard')

        return "Invalid login!"

    return render_template('login.html')

# ---------------- LOGOUT ----------------
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

# ---------------- ADMIN ----------------
@app.route('/admin')
def admin():
    if 'user_id' not in session or session['role'] != 'admin':
        return redirect('/login')

    db = get_db()
    users = db.execute("SELECT * FROM users WHERE approved=0").fetchall()
    workers = db.execute("SELECT * FROM users WHERE role='worker' AND approved=1").fetchall()
    tasks = db.execute("SELECT * FROM tasks").fetchall()
    db.close()

    return render_template('admin_dashboard.html', users=users, workers=workers, tasks=tasks)

# Approve user
@app.route('/approve/<int:user_id>')
def approve(user_id):
    if session.get('role') != 'admin':
        return redirect('/login')

    db = get_db()
    db.execute("UPDATE users SET approved=1 WHERE id=?", (user_id,))
    db.commit()
    db.close()

    return redirect('/admin')

# Assign task
@app.route('/assign', methods=['POST'])
def assign():
    if session.get('role') != 'admin':
        return redirect('/login')

    title = request.form['title']
    desc = request.form['desc']
    user_id = request.form['user_id']

    db = get_db()
    db.execute("INSERT INTO tasks(title,description,assigned_to) VALUES(?,?,?)",
               (title, desc, user_id))
    db.commit()
    db.close()

    return redirect('/admin')

# ---------------- WORKER DASHBOARD ----------------
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect('/login')

    db = get_db()
    tasks = db.execute("SELECT * FROM tasks WHERE assigned_to=?",
                       (session['user_id'],)).fetchall()
    db.close()

    return render_template('dashboard.html', tasks=tasks)

# ---------------- REPORT ----------------
@app.route('/report', methods=['GET', 'POST'])
def report():
    if 'user_id' not in session:
        return redirect('/login')

    if request.method == 'POST':
        content = request.form['report']

        db = get_db()
        db.execute("INSERT INTO reports(user_id,content) VALUES(?,?)",
                   (session['user_id'], content))
        db.commit()
        db.close()

        return "Report submitted!"

    return render_template('submit_report.html')

# ---------------- CHAT ----------------
@app.route('/chat', methods=['GET', 'POST'])
def chat():
    if 'user_id' not in session:
        return redirect('/login')

    db = get_db()

    if request.method == 'POST':
        message = request.form['message']
        db.execute("INSERT INTO chat(username,message) VALUES(?,?)",
                   (str(session['user_id']), message))
        db.commit()

    messages = db.execute("SELECT * FROM chat").fetchall()
    db.close()

    return render_template('chat.html', messages=messages)

# ---------------- RUN ----------------
if __name__ == '__main__':
    app.run(debug=True)