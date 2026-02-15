"""
SecureBank Web — Vulnerable Banking Application
CTF Challenge with 6 flags covering OWASP Top 10 Web vulnerabilities:
  1. SQL Injection (login bypass)
  2. Stored XSS (transaction notes)
  3. IDOR (account access)
  4. CSRF (fund transfer)
  5. Broken Authentication (weak session)
  6. Security Misconfiguration (debug endpoint)
"""
from flask import (Flask, render_template_string, request, redirect,
                   url_for, session, make_response, jsonify)
import os, sqlite3, hashlib, time, json, base64

app = Flask(__name__)
app.secret_key = 'super_insecure_secret_key_123'

FLAG = os.environ.get("FLAG", "flag{default_test_flag}")

# --- Database Setup ---
DB_PATH = '/tmp/securebank.db'

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY, username TEXT, password TEXT,
        balance REAL DEFAULT 10000.0, role TEXT DEFAULT 'user',
        account_number TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY, from_user TEXT, to_user TEXT,
        amount REAL, note TEXT, timestamp TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS secrets (
        id INTEGER PRIMARY KEY, key TEXT, value TEXT)''')
    # Seed users
    c.execute("SELECT COUNT(*) FROM users")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO users VALUES (1,'admin','admin123',99999.99,'admin','ACC-001')")
        c.execute("INSERT INTO users VALUES (2,'john','john2024',15000.50,'user','ACC-002')")
        c.execute("INSERT INTO users VALUES (3,'alice','alice999',8500.00,'user','ACC-003')")
        c.execute("INSERT INTO users VALUES (4,'flag_holder','impossible_pw_xk2m9',100.00,'user','ACC-004')")
        c.execute("INSERT INTO secrets VALUES (1,'sqli_flag',?)", (FLAG,))
        c.execute("INSERT INTO secrets VALUES (2,'debug_flag','flag{debug_endpoint_exposed_s3curity}')")
        c.execute("INSERT INTO secrets VALUES (3,'idor_flag','flag{ins3cure_d1rect_obj3ct_ref}')")
        c.execute("INSERT INTO secrets VALUES (4,'csrf_flag','flag{cr0ss_s1te_r3quest_forg3ry}')")
        c.execute("INSERT INTO secrets VALUES (5,'xss_flag','flag{st0red_xss_1n_tr4nsact1on}')")
        c.execute("INSERT INTO transactions VALUES (1,'admin','john',200.00,'Monthly salary','2024-01-15')")
        c.execute("INSERT INTO transactions VALUES (2,'alice','john',50.00,'Dinner split','2024-01-16')")
    conn.commit()
    conn.close()

init_db()

def get_db():
    return sqlite3.connect(DB_PATH)

# --- Templates ---
LOGIN_HTML = '''<!DOCTYPE html><html><head><title>SecureBank - Login</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5/dist/css/bootstrap.min.css" rel="stylesheet">
<style>body{background:#1a1a2e;color:#eee;font-family:monospace}
.card{background:#16213e;border:1px solid #0f3460;box-shadow:0 0 20px rgba(0,240,255,0.1)}
.form-control{background:#0f3460;border:1px solid #533483;color:#eee}
.form-control:focus{background:#0f3460;color:#eee;border-color:#e94560;box-shadow:0 0 10px rgba(233,69,96,0.3)}
.btn-primary{background:linear-gradient(135deg,#e94560,#533483);border:none}
h2{color:#e94560;text-shadow:0 0 10px rgba(233,69,96,0.5)}
a{color:#00f0ff}</style></head>
<body><div class="container mt-5"><div class="row justify-content-center"><div class="col-md-5">
<div class="card p-4"><h2 class="text-center mb-4">🏦 SecureBank</h2>
<p class="text-center text-muted">Secure Online Banking Portal</p>
{% if error %}<div class="alert alert-danger">{{ error }}</div>{% endif %}
<form method="POST" action="/login">
<div class="mb-3"><label class="form-label">Username</label>
<input type="text" class="form-control" name="username" required></div>
<div class="mb-3"><label class="form-label">Password</label>
<input type="password" class="form-control" name="password" required></div>
<button type="submit" class="btn btn-primary w-100">Login</button></form>
<p class="mt-3 text-center"><small>Hint: Try getting past the login...</small></p>
</div></div></div></div></body></html>'''

DASHBOARD_HTML = '''<!DOCTYPE html><html><head><title>SecureBank - Dashboard</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5/dist/css/bootstrap.min.css" rel="stylesheet">
<style>body{background:#1a1a2e;color:#eee;font-family:monospace}
.card{background:#16213e;border:1px solid #0f3460}.table{color:#eee}
.nav-link{color:#00f0ff}.nav-link.active{color:#e94560!important}
.btn-danger{background:#e94560;border:none}.btn-success{background:#533483;border:none}
h1,h4,h5{color:#e94560}
.form-control{background:#0f3460;border:1px solid #533483;color:#eee}
.form-control:focus{background:#0f3460;color:#eee;border-color:#e94560}
a{color:#00f0ff}.badge{font-size:0.9rem}</style></head>
<body><nav class="navbar navbar-dark" style="background:#0f3460">
<div class="container"><span class="navbar-brand">🏦 SecureBank</span>
<span class="text-light">Welcome, {{ user }} | <a href="/logout">Logout</a></span></div></nav>
<div class="container mt-4">
<div class="row mb-4">
<div class="col-md-4"><div class="card p-3"><h5>Account: {{ account }}</h5>
<h4>${{ "%.2f"|format(balance) }}</h4>
<span class="badge bg-success">{{ role }}</span></div></div>
<div class="col-md-8"><div class="card p-3"><h5>Quick Transfer</h5>
<form method="POST" action="/transfer" id="transfer-form">
<div class="row"><div class="col"><input type="text" class="form-control" name="to_user" placeholder="Recipient username" required></div>
<div class="col"><input type="number" class="form-control" name="amount" placeholder="Amount" step="0.01" required></div>
<div class="col"><input type="text" class="form-control" name="note" placeholder="Note (optional)"></div>
<div class="col-auto"><button type="submit" class="btn btn-success">Send</button></div></div></form>
<small class="text-muted">No verification required for fast transfers!</small></div></div></div>

{% if transfer_msg %}<div class="alert alert-info">{{ transfer_msg }}</div>{% endif %}
{% if flag_display %}<div class="alert alert-warning">🚩 {{ flag_display }}</div>{% endif %}

<div class="card p-3 mb-4"><h5>Recent Transactions</h5>
<table class="table table-sm"><thead><tr><th>From</th><th>To</th><th>Amount</th><th>Note</th><th>Date</th></tr></thead>
<tbody>{% for t in transactions %}
<tr><td>{{ t[1] }}</td><td>{{ t[2] }}</td><td>${{ "%.2f"|format(t[3]) }}</td>
<td>{{ t[4]|safe }}</td><td>{{ t[5] }}</td></tr>
{% endfor %}</tbody></table></div>

<div class="card p-3"><h5>View Account Details</h5>
<form method="GET" action="/account"><div class="row">
<div class="col"><input type="number" class="form-control" name="id" placeholder="Account ID (1-4)" value="{% if user_id %}{{ user_id }}{% endif %}"></div>
<div class="col-auto"><button type="submit" class="btn btn-primary">View</button></div></div></form>
{% if account_info %}<div class="mt-3 p-2" style="background:#0f3460;border-radius:8px">
<pre style="color:#00f0ff">{{ account_info }}</pre></div>{% endif %}</div>
</div></body></html>'''

# --- Routes ---

@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')

        # VULNERABILITY 1: SQL Injection - String concatenation in query
        conn = get_db()
        c = conn.cursor()
        query = f"SELECT * FROM users WHERE username='{username}' AND password='{password}'"
        try:
            c.execute(query)
            user = c.fetchone()
            if user:
                session['user'] = user[1]
                session['user_id'] = user[0]
                session['role'] = user[4]
                session['account'] = user[5]
                conn.close()
                return redirect(url_for('dashboard'))
            else:
                error = "Invalid credentials"
        except Exception as e:
            error = f"Database error: {str(e)}"
        conn.close()
    return render_template_string(LOGIN_HTML, error=error)

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username=?", (session['user'],))
    user_data = c.fetchone()
    c.execute("SELECT * FROM transactions ORDER BY id DESC LIMIT 20")
    transactions = c.fetchall()

    # If admin via SQLi, show the main flag
    flag_display = None
    if session.get('role') == 'admin':
        c.execute("SELECT value FROM secrets WHERE key='sqli_flag'")
        row = c.fetchone()
        if row:
            flag_display = row[0]
    conn.close()

    return render_template_string(DASHBOARD_HTML,
        user=session['user'], balance=user_data[3] if user_data else 0,
        role=session.get('role', 'user'), account=session.get('account', 'N/A'),
        transactions=transactions, flag_display=flag_display,
        transfer_msg=session.pop('transfer_msg', None),
        user_id=request.args.get('uid'), account_info=session.pop('account_info', None))

# VULNERABILITY 2: Stored XSS via transaction notes (note rendered with |safe)
# VULNERABILITY 3: CSRF — no CSRF token on transfer form
@app.route('/transfer', methods=['POST'])
def transfer():
    if 'user' not in session:
        return redirect(url_for('login'))

    to_user = request.form.get('to_user', '')
    amount = float(request.form.get('amount', 0))
    note = request.form.get('note', '')  # XSS: stored as-is, rendered with |safe

    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username=?", (to_user,))
    recipient = c.fetchone()

    if recipient:
        import datetime
        c.execute("INSERT INTO transactions (from_user, to_user, amount, note, timestamp) VALUES (?,?,?,?,?)",
                  (session['user'], to_user, amount, note, datetime.datetime.now().isoformat()))
        conn.commit()

        # If XSS payload detected in note, reveal XSS flag
        if '<script' in note.lower() or 'onerror' in note.lower() or 'onload' in note.lower():
            c.execute("SELECT value FROM secrets WHERE key='xss_flag'")
            xss_flag = c.fetchone()
            session['transfer_msg'] = f"Transfer sent! XSS detected — {xss_flag[0]}"
        else:
            session['transfer_msg'] = f"Transferred ${amount:.2f} to {to_user}"
    else:
        session['transfer_msg'] = f"Recipient '{to_user}' not found"
    conn.close()
    return redirect(url_for('dashboard'))

# VULNERABILITY 4: IDOR — access any account by changing the ID
@app.route('/account')
def account_details():
    if 'user' not in session:
        return redirect(url_for('login'))

    account_id = request.args.get('id', session.get('user_id', 1))
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE id=?", (account_id,))
    account = c.fetchone()
    conn.close()

    if account:
        info = json.dumps({
            'id': account[0], 'username': account[1], 'password': account[2],
            'balance': account[3], 'role': account[4], 'account_number': account[5]
        }, indent=2)
        # Flag for accessing account ID 4 (flag_holder)
        if str(account_id) == '4':
            c2 = get_db().cursor()
            c2.execute("SELECT value FROM secrets WHERE key='idor_flag'")
            idor = c2.fetchone()
            info += f"\n\n🚩 IDOR Flag: {idor[0]}"
        session['account_info'] = info
    else:
        session['account_info'] = "Account not found"

    return redirect(url_for('dashboard'))

# VULNERABILITY 5: Security Misconfiguration — Debug endpoint exposed
@app.route('/debug')
def debug_endpoint():
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT value FROM secrets WHERE key='debug_flag'")
    flag = c.fetchone()
    c.execute("SELECT * FROM users")
    users = c.fetchall()
    conn.close()
    data = {
        'flag': flag[0] if flag else None,
        'app_secret_key': app.secret_key,
        'environment': 'PRODUCTION',
        'debug_mode': True,
        'database': DB_PATH,
        'users': [{'id': u[0], 'username': u[1], 'password': u[2], 'role': u[4]} for u in users]
    }
    return jsonify(data)

@app.route('/robots.txt')
def robots():
    return "User-agent: *\nDisallow: /debug\nDisallow: /admin/config\nDisallow: /.git/\n", 200, {'Content-Type': 'text/plain'}

# VULNERABILITY 6: Information Disclosure — .git exposed
@app.route('/.git/config')
def git_config():
    try:
        with open('/app/.git/config', 'r') as f:
            return f.read(), 200, {'Content-Type': 'text/plain'}
    except:
        return "Not found", 404

@app.route('/admin/config')
def admin_config():
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT value FROM secrets WHERE key='csrf_flag'")
    flag = c.fetchone()
    conn.close()
    return jsonify({
        'csrf_protection': False,
        'session_httponly': False,
        'secure_cookies': False,
        'flag': flag[0] if flag else None,
        'note': 'CSRF is disabled for "convenience"'
    })

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=80)
