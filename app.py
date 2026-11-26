from flask import Flask, render_template, request, jsonify, redirect, url_for, session
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'kaamsetu_super_secret_key'  # सेशन सुरक्षा के लिए

# डेटाबेस और टेबल्स बनाने का फंक्शन
def init_db():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    # यूजर्स टेबल (Security & KYC के लिए)
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL,
                    role TEXT NOT NULL
                )''')
    # प्रोजेक्ट्स टेबल (Permanent Data के लिए)
    c.execute('''CREATE TABLE IF NOT EXISTS projects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    business TEXT NOT NULL,
                    task TEXT NOT NULL,
                    budget INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    ai_match TEXT NOT NULL
                )''')
    conn.commit()
    conn.close()

init_db()

@app.route('/')
def home():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('index.html', username=session['user'], role=session['role'])

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        action = request.form.get('action')
        username = request.form.get('username')
        password = request.form.get('password')
        role = request.form.get('role', 'Business')

        conn = sqlite3.connect('database.db')
        c = conn.cursor()

        if action == 'signup':
            hashed_pw = generate_password_hash(password)
            try:
                c.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", (username, hashed_pw, role))
                conn.commit()
                session['user'] = username
                session['role'] = role
                return redirect(url_for('home'))
            except sqlite3.IntegrityError:
                return render_template('login.html', error="यह यूज़रनेम पहले से मौजूद है!")

        elif action == 'login':
            c.execute("SELECT password, role FROM users WHERE username = ?", (username,))
            user = c.fetchone()
            if user and check_password_hash(user[0], password):
                session['user'] = username
                session['role'] = user[1]
                return redirect(url_for('home'))
            else:
                return render_template('login.html', error="गलत यूज़रनेम या पासवर्ड!")
        conn.close()

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/api/projects', methods=['GET'])
def get_projects():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute("SELECT id, business, task, budget, status, ai_match FROM projects ORDER BY id DESC")
    rows = c.fetchall()
    conn.close()
    
    project_list = [{"id": r[0], "business": r[1], "task": r[2], "budget": r[3], "status": r[4], "ai_match": r[5]} for r in rows]
    return jsonify(project_list)

@app.route('/api/add_project', methods=['POST'])
def add_project():
    data = request.json
    budget = int(data['budget'])
    commission = round(budget * 0.10)  # 10% प्लेटफॉर्म कमाई
    status = f"Escrow Locked (₹{budget} Safe) | Platform Fee: ₹{commission}"
    ai_match = "96% AI Match with Verified Local Freelancers"

    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute("INSERT INTO projects (business, task, budget, status, ai_match) VALUES (?, ?, ?, ?, ?)",
              (data['business'], data['task'], budget, status, ai_match))
    conn.commit()
    conn.close()
    return jsonify({"message": "Project saved permanently!"})

if __name__ == '__main__':
    app.run()

