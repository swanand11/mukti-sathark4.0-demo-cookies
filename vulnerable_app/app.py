from flask import Flask, request, redirect, make_response, render_template, url_for, jsonify
import sqlite3, time, os
from flask_cors import CORS as cors

app = Flask(__name__)
cors(app)

# ─── .env (intentionally public — demo of leaked secrets) ────────────────────
SECRET_KEY   = "super_secret_key_123"         
DB_PASSWORD  = "db_pass_dont_share"           
API_KEY      = "sk-live-abc123xyz-DO-NOT-SHARE" 

# ─── IN-MEMORY SQLITE (reset on every run) ───────────────────────────────────
def get_db():
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    return conn

# Persist a single connection for the demo session
import threading
_local = threading.local()

def db():
    if not hasattr(_local, "conn") or _local.conn is None:
        _local.conn = sqlite3.connect(":memory:", check_same_thread=False)
        _local.conn.row_factory = sqlite3.Row
        cur = _local.conn.cursor()
        cur.executescript("""
            CREATE TABLE users (
                id       INTEGER PRIMARY KEY,
                username TEXT,
                password TEXT,
                role     TEXT,
                email    TEXT
            );
            INSERT INTO users VALUES (1,'admin',   'admin123',  'admin', 'admin@cookie-carnival.dev');
            INSERT INTO users VALUES (2,'Shrihari','haripw',    'user',  'shrihari@example.com');
            INSERT INTO users VALUES (3,'Sandhesh','sandheshpw','user',  'sandhesh@example.com');

            CREATE TABLE secret_notes (
                id      INTEGER PRIMARY KEY,
                user_id INTEGER,
                note    TEXT
            );
            INSERT INTO secret_notes VALUES (1,1,'Flag: CTF{sql1_w1ns_4g4in}');
            INSERT INTO secret_notes VALUES (2,2,'Reminder: rotate passwords');
            INSERT INTO secret_notes VALUES (3,3,'Meeting at 3pm');
        """)
        _local.conn.commit()
    return _local.conn


# ─── ROUTES ──────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    return render_template('index.html')


# VULN 1 — Insecure cookie (no HttpOnly / Secure / SameSite)
# VULN 2 — SQL Injection: raw string concat in query
@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    sqli_query = None
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')

        # ⚠️  INTENTIONAL SQL INJECTION — never do this in prod
        query = f"SELECT * FROM users WHERE username = '{username}' AND password = '{password}'"
        sqli_query = query

        try:
            cur = db().cursor()
            cur.execute(query)
            user = cur.fetchone()
        except Exception as e:
            return render_template('login.html', error=f"DB Error: {e}", sqli_query=query)

        if user:
            cookie_value = f"user={user['username']};role={user['role']}"
            resp = make_response(redirect(url_for('profile')))
            # ⚠️  No HttpOnly, no Secure, no SameSite
            resp.set_cookie('session', cookie_value, path='/',
                            httponly=False, secure=False, samesite=None)
            return resp
        error = "Invalid credentials"

    return render_template('login.html', error=error, sqli_query=sqli_query)


@app.route('/profile')
def profile():
    session_cookie = request.cookies.get('session')
    username_display, role = "Guest", "none"
    if session_cookie:
        parts = dict(p.split('=', 1) for p in session_cookie.split(';') if '=' in p)
        username_display = parts.get('user', 'Guest')
        role = parts.get('role', 'none')
    return render_template('profile.html',
                           username=username_display,
                           role=role,
                           raw_cookie=session_cookie)


# VULN 1b — Cookie forging: role can be set by editing cookie client-side
@app.route('/change_role')
def change_role():
    newrole = request.args.get('role', 'user')
    session_cookie = request.cookies.get('session', '')
    if session_cookie and '=' in session_cookie:
        parts = dict(p.split('=', 1) for p in session_cookie.split(';') if '=' in p)
        user = parts.get('user', 'guest')
        new_cookie = f"user={user};role={newrole}"
        resp = make_response(redirect(url_for('profile')))
        resp.set_cookie('session', new_cookie, path='/', httponly=False, secure=False, samesite=None)
        return resp
    return "No session", 401


# VULN 3 — No rate limiting: hammer this all day
# VULN 2b — Also SQL injectable
@app.route('/api/search')
def api_search():
    q = request.args.get('q', '')
    # ⚠️  Raw string concat → SQLi
    query = f"SELECT id, username, email, role FROM users WHERE username LIKE '%{q}%'"
    try:
        cur = db().cursor()
        cur.execute(query)
        rows = [dict(r) for r in cur.fetchall()]
    except Exception as e:
        return jsonify({"error": str(e), "query": query}), 500

    # Simulate a slow endpoint (no caching, no throttle)
    return jsonify({
        "query": query,       # ⚠️  Leaks raw SQL
        "results": rows,
        "timestamp": time.time()
    })


# VULN: Debug/admin endpoint with no auth check
@app.route('/api/admin/users')
def admin_users():
    cur = db().cursor()
    cur.execute("SELECT * FROM users")
    rows = [dict(r) for r in cur.fetchall()]
    return jsonify({"users": rows, "env": {
        "SECRET_KEY": SECRET_KEY,
        "DB_PASSWORD": DB_PASSWORD,
        "API_KEY": API_KEY
    }})


if __name__ == "__main__":
    app.run(port=5000, debug=True)