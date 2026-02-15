"""
PayFlow API — Vulnerable REST API Banking Service
CTF Challenge covering OWASP API Security Top 10:
  1. BOLA (Broken Object Level Authorization)
  2. Broken Authentication (JWT weak secret)
  3. Mass Assignment (role escalation)
  4. Excessive Data Exposure
  5. Rate Limiting bypass (PIN brute-force)
  6. SSRF (Server-Side Request Forgery)
"""
from flask import Flask, request, jsonify, render_template_string
import jwt, json, os, sqlite3, hashlib, time, urllib.request

app = Flask(__name__)
FLAG = os.environ.get("FLAG", "flag{default_test_flag}")
JWT_SECRET = "secret"  # VULNERABILITY: Weak JWT secret

DB_PATH = '/tmp/payflow.db'

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT,
        email TEXT, pin TEXT, role TEXT DEFAULT 'user',
        balance REAL DEFAULT 5000.0, ssn TEXT, phone TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY, user_id INTEGER, to_user_id INTEGER,
        amount REAL, description TEXT, timestamp REAL, status TEXT DEFAULT 'completed')''')
    c.execute('''CREATE TABLE IF NOT EXISTS api_keys (
        id INTEGER PRIMARY KEY, user_id INTEGER, key TEXT, scope TEXT)''')
    c.execute("SELECT COUNT(*) FROM users")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO users VALUES (1,'admin','admin_pw_never_guess','admin@payflow.internal','1337','admin',999999.99,'123-45-6789','555-0100')")
        c.execute("INSERT INTO users VALUES (2,'user1','password123','user1@email.com','4521','user',5000.00,'987-65-4321','555-0101')")
        c.execute("INSERT INTO users VALUES (3,'user2','letmein','user2@email.com','0000','user',3200.50,'111-22-3333','555-0102')")
        c.execute("INSERT INTO users VALUES (4,'flag_vault','impossible','vault@internal','9999','vault',0.01,'000-00-0000','555-0199')")
        c.execute("INSERT INTO api_keys VALUES (1,1,'ak_admin_super_secret_key','full')")
        c.execute("INSERT INTO api_keys VALUES (2,2,'ak_user_basic_key','read')")
        c.execute("INSERT INTO transactions VALUES (1,1,2,500.00,'Bonus payment',?,?)", (time.time(),'completed'))
        c.execute("INSERT INTO transactions VALUES (2,2,3,100.00,'Dinner split',?,?)", (time.time(),'completed'))
        c.execute("INSERT INTO transactions VALUES (3,1,4,0.01,'Flag deposit',?,?)", (time.time(),'completed'))
    conn.commit()
    conn.close()

init_db()

def get_db():
    return sqlite3.connect(DB_PATH)

def get_current_user():
    auth = request.headers.get('Authorization', '')
    if auth.startswith('Bearer '):
        try:
            payload = jwt.decode(auth[7:], JWT_SECRET, algorithms=["HS256"])
            return payload
        except:
            return None
    return None

INDEX_HTML = '''<!DOCTYPE html><html><head><title>PayFlow API</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5/dist/css/bootstrap.min.css" rel="stylesheet">
<style>body{background:#0a0a1a;color:#c9d1d9;font-family:'Courier New',monospace}
.card{background:#161b22;border:1px solid #30363d}h1{color:#58a6ff}
code{color:#7ee787;background:#0d1117;padding:2px 6px;border-radius:4px}
.endpoint{border-left:3px solid #58a6ff;padding:8px 16px;margin:8px 0;background:#0d1117}
.method{font-weight:bold;padding:2px 8px;border-radius:4px;font-size:0.8rem}
.get{background:#238636;color:white}.post{background:#1f6feb;color:white}
.put{background:#d29922;color:white}.delete{background:#da3633;color:white}
pre{background:#0d1117;padding:16px;border-radius:8px;border:1px solid #30363d;overflow-x:auto}</style></head>
<body><div class="container mt-4"><h1>🔗 PayFlow API v2.1</h1>
<p class="text-muted">Banking API - Internal Documentation</p>
<div class="card p-4 mb-3"><h5>Authentication</h5>
<p>Login to get a JWT token, then use it in the <code>Authorization: Bearer TOKEN</code> header.</p>
<div class="endpoint"><span class="method post">POST</span> <code>/api/auth/login</code> — Login with username & password</div>
<div class="endpoint"><span class="method post">POST</span> <code>/api/auth/register</code> — Register new account</div>
<div class="endpoint"><span class="method get">GET</span> <code>/api/users</code> — List all users</div>
<div class="endpoint"><span class="method get">GET</span> <code>/api/users/{id}</code> — Get user details</div>
<div class="endpoint"><span class="method get">GET</span> <code>/api/transactions/{id}</code> — Get transaction</div>
<div class="endpoint"><span class="method post">POST</span> <code>/api/transfer</code> — Transfer funds</div>
<div class="endpoint"><span class="method post">POST</span> <code>/api/verify-pin</code> — Verify PIN code</div>
<div class="endpoint"><span class="method post">POST</span> <code>/api/webhook</code> — Register webhook callback</div>
</div>
<div class="card p-4"><h5>Quick Test</h5>
<pre>curl -X POST http://HOST/api/auth/login \\
  -H "Content-Type: application/json" \\
  -d '{"username":"user1","password":"password123"}'</pre></div>
</div></body></html>'''

@app.route('/')
def index():
    return render_template_string(INDEX_HTML)

# --- Auth Endpoints ---
@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'JSON body required'}), 400
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username=? AND password=?",
              (data.get('username',''), data.get('password','')))
    user = c.fetchone()
    conn.close()
    if user:
        token = jwt.encode({
            'user_id': user[0], 'username': user[1], 'role': user[5],
            'exp': time.time() + 86400
        }, JWT_SECRET, algorithm="HS256")
        return jsonify({'success': True, 'token': token,
                       'message': f'Welcome {user[1]}! JWT secret is pretty simple...'})
    return jsonify({'error': 'Invalid credentials'}), 401

# VULNERABILITY 3: Mass Assignment — role field accepted during registration
@app.route('/api/auth/register', methods=['POST'])
def register():
    data = request.get_json()
    if not data or 'username' not in data or 'password' not in data:
        return jsonify({'error': 'username and password required'}), 400

    conn = get_db()
    c = conn.cursor()
    try:
        # Mass assignment: ALL fields from request body are inserted
        c.execute("INSERT INTO users (username, password, email, pin, role, balance, ssn, phone) VALUES (?,?,?,?,?,?,?,?)",
                  (data.get('username'), data.get('password'), data.get('email',''),
                   data.get('pin','0000'), data.get('role','user'),
                   data.get('balance', 5000.0), data.get('ssn',''), data.get('phone','')))
        conn.commit()
        user_id = c.lastrowid
        conn.close()

        # If user registered as admin via mass assignment
        if data.get('role') == 'admin':
            return jsonify({'success': True, 'user_id': user_id,
                           'flag': 'flag{m4ss_4ss1gnment_r0le_esc4lation}',
                           'message': 'Registered as admin via mass assignment!'})
        return jsonify({'success': True, 'user_id': user_id})
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({'error': 'Username already exists'}), 409

# VULNERABILITY 4: Excessive Data Exposure — leaks passwords, SSN, internal data
@app.route('/api/users', methods=['GET'])
def list_users():
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM users")
    users = c.fetchall()
    c.execute("SELECT * FROM api_keys")
    keys = c.fetchall()
    conn.close()
    return jsonify({
        'users': [{'id':u[0],'username':u[1],'password':u[2],'email':u[3],
                   'pin':u[4],'role':u[5],'balance':u[6],'ssn':u[7],'phone':u[8]} for u in users],
        'api_keys': [{'id':k[0],'user_id':k[1],'key':k[2],'scope':k[3]} for k in keys],
        'flag': 'flag{3xc3ss1ve_d4ta_3xp0sure_api}'
    })

# VULNERABILITY 1: BOLA — access any transaction without authorization
@app.route('/api/transactions/<int:tid>', methods=['GET'])
def get_transaction(tid):
    user = get_current_user()
    conn = get_db()
    c = conn.cursor()
    # No check that the transaction belongs to the authenticated user!
    c.execute("SELECT * FROM transactions WHERE id=?", (tid,))
    t = c.fetchone()
    conn.close()
    if t:
        result = {'id':t[0],'user_id':t[1],'to_user_id':t[2],'amount':t[3],
                  'description':t[4],'timestamp':t[5],'status':t[6]}
        if tid == 3:
            result['flag'] = 'flag{br0ken_obj3ct_l3vel_auth0rization}'
        return jsonify(result)
    return jsonify({'error': 'Transaction not found'}), 404

# Transfer endpoint
@app.route('/api/transfer', methods=['POST'])
def transfer():
    user = get_current_user()
    if not user:
        return jsonify({'error': 'Authentication required'}), 401
    data = request.get_json()
    conn = get_db()
    c = conn.cursor()
    c.execute("INSERT INTO transactions (user_id, to_user_id, amount, description, timestamp) VALUES (?,?,?,?,?)",
              (user['user_id'], data.get('to_user_id',0), data.get('amount',0),
               data.get('description',''), time.time()))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'message': 'Transfer completed'})

# VULNERABILITY 2: JWT with weak secret — forge admin tokens
@app.route('/api/admin/flag', methods=['GET'])
def admin_flag():
    user = get_current_user()
    if not user:
        return jsonify({'error': 'Authentication required'}), 401
    if user.get('role') != 'admin':
        return jsonify({'error': 'Admin access required','hint': 'The JWT secret might be guessable...'}), 403
    return jsonify({'flag': FLAG, 'message': 'JWT forged successfully!'})

# VULNERABILITY 5: No Rate Limiting on PIN verification
@app.route('/api/verify-pin', methods=['POST'])
def verify_pin():
    data = request.get_json()
    username = data.get('username', '')
    pin = data.get('pin', '')

    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT pin FROM users WHERE username=?", (username,))
    user = c.fetchone()
    conn.close()

    if user and user[0] == pin:
        if username == 'admin':
            return jsonify({'success': True, 'flag': 'flag{n0_r4te_l1m1t_p1n_brut3force}'})
        return jsonify({'success': True, 'message': 'PIN verified'})
    return jsonify({'success': False, 'message': 'Invalid PIN'})

# VULNERABILITY 6: SSRF — webhook URL fetched server-side
@app.route('/api/webhook', methods=['POST'])
def webhook():
    user = get_current_user()
    if not user:
        return jsonify({'error': 'Authentication required'}), 401
    data = request.get_json()
    callback_url = data.get('url', '')

    if not callback_url:
        return jsonify({'error': 'url parameter required'}), 400

    try:
        # SSRF: Fetches arbitrary URLs from the server side
        req = urllib.request.urlopen(callback_url, timeout=5)
        content = req.read().decode('utf-8', errors='replace')[:2000]

        if 'file://' in callback_url or '127.0.0.1' in callback_url or 'localhost' in callback_url:
            return jsonify({'success': True, 'response': content,
                           'flag': 'flag{ssrf_s3rver_s1de_r3quest_f0rgery}'})
        return jsonify({'success': True, 'response': content})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Hidden internal endpoint
@app.route('/internal/health', methods=['GET'])
def health():
    return jsonify({'status': 'healthy', 'internal': True,
                   'secrets': {'jwt_secret': JWT_SECRET, 'db_path': DB_PATH}})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=80)
