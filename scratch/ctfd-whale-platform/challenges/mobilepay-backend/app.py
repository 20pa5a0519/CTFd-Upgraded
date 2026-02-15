"""
MobilePay Backend — Mobile Banking API
CTF Challenge covering Mobile Security vulnerabilities:
  1. Hardcoded API Key in response headers
  2. Weak Encryption (Base64 "encrypted" tokens)
  3. Insecure Data Storage (debug storage endpoint)
  4. Missing Function Level Access Control
  5. Broken Cryptography (weak HMAC)
  6. Insecure Deserialization (pickle)
"""
from flask import Flask, request, jsonify, render_template_string, make_response
import jwt, json, os, sqlite3, base64, hashlib, hmac, time, pickle, binascii

app = Flask(__name__)
FLAG = os.environ.get("FLAG", "flag{default_test_flag}")
API_SECRET_KEY = "mobilepay_2024"
HMAC_KEY = b"key"  # VULNERABILITY: Extremely weak HMAC key

DB_PATH = '/tmp/mobilepay.db'

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS accounts (
        id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT,
        phone TEXT, balance REAL DEFAULT 10000.0, account_type TEXT DEFAULT 'basic',
        kyc_status TEXT DEFAULT 'pending')''')
    c.execute('''CREATE TABLE IF NOT EXISTS otp_codes (
        id INTEGER PRIMARY KEY, phone TEXT, code TEXT, expires REAL)''')
    c.execute("SELECT COUNT(*) FROM accounts")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO accounts VALUES (1,'admin','superadmin','555-0001',500000.0,'premium','verified')")
        c.execute("INSERT INTO accounts VALUES (2,'testuser','mobile123','555-0002',10000.0,'basic','pending')")
        c.execute("INSERT INTO accounts VALUES (3,'demo','demo123','555-0003',5000.0,'basic','pending')")
    conn.commit()
    conn.close()

init_db()

def get_db():
    return sqlite3.connect(DB_PATH)

INDEX_HTML = '''<!DOCTYPE html><html><head><title>MobilePay API</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5/dist/css/bootstrap.min.css" rel="stylesheet">
<style>body{background:#0f0f23;color:#ccc;font-family:'Courier New',monospace}
.card{background:#1a1a3e;border:1px solid #333366}h1{color:#ffcc00}
code{color:#00ff41;background:#0a0a1a;padding:2px 6px;border-radius:4px}
.endpoint{border-left:3px solid #ffcc00;padding:8px 16px;margin:8px 0;background:#0a0a1a}
pre{background:#0a0a1a;padding:16px;border-radius:8px;border:1px solid #333366}</style></head>
<body><div class="container mt-4"><h1>📱 MobilePay API v3.0</h1>
<p class="text-muted">Mobile Banking Backend — Developer Documentation</p>
<div class="card p-4 mb-3"><h5 style="color:#ffcc00">Endpoints</h5>
<div class="endpoint"><code>POST /api/v3/auth/login</code> — Authenticate</div>
<div class="endpoint"><code>GET /api/v3/account/balance</code> — Check balance</div>
<div class="endpoint"><code>POST /api/v3/payment/send</code> — Send payment</div>
<div class="endpoint"><code>GET /api/v3/account/statement</code> — Get statement</div>
<div class="endpoint"><code>POST /api/v3/auth/otp/verify</code> — Verify OTP</div>
<div class="endpoint"><code>POST /api/v3/session/restore</code> — Restore session</div>
<div class="endpoint"><code>GET /api/v3/admin/users</code> — Admin: list users</div>
<div class="endpoint"><code>GET /api/v3/admin/config</code> — Admin: system config</div>
<div class="endpoint"><code>GET /api/debug/storage</code> — Debug storage (dev only)</div>
</div>
<div class="card p-4"><h5 style="color:#ffcc00">Quick Start</h5>
<pre>curl -X POST http://HOST/api/v3/auth/login \\
  -H "Content-Type: application/json" \\
  -d '{"username":"testuser","password":"mobile123"}'</pre></div>
</div></body></html>'''

@app.route('/')
def index():
    return render_template_string(INDEX_HTML)

# Login — VULNERABILITY 1: Hardcoded API Key leaked in response headers
@app.route('/api/v3/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'JSON body required'}), 400
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM accounts WHERE username=? AND password=?",
              (data.get('username',''), data.get('password','')))
    user = c.fetchone()
    conn.close()
    if user:
        # VULNERABILITY 2: Weak encryption — just Base64 encoding
        token_data = json.dumps({'user_id': user[0], 'username': user[1], 'role': user[5], 'ts': time.time()})
        encrypted_token = base64.b64encode(token_data.encode()).decode()

        resp = make_response(jsonify({
            'success': True,
            'token': encrypted_token,
            'message': 'Login successful. Token is encrypted for security.'
        }))
        # VULNERABILITY 1: API key in response header
        resp.headers['X-API-Key'] = API_SECRET_KEY
        resp.headers['X-Internal-Flag'] = 'flag{h4rdc0ded_4pi_k3y_1n_h3aders}'
        resp.headers['X-Debug-Mode'] = 'true'
        return resp
    return jsonify({'error': 'Invalid credentials'}), 401

def get_user_from_token():
    token = request.headers.get('X-Auth-Token', '')
    if not token:
        return None
    try:
        decoded = json.loads(base64.b64decode(token).decode())
        return decoded
    except:
        return None

# Balance check
@app.route('/api/v3/account/balance', methods=['GET'])
def balance():
    user = get_user_from_token()
    if not user:
        return jsonify({'error': 'X-Auth-Token header required'}), 401
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT balance FROM accounts WHERE id=?", (user.get('user_id'),))
    row = c.fetchone()
    conn.close()
    if row:
        # VULNERABILITY 2: If user decoded and modified the Base64 token
        if user.get('role') == 'premium' and user.get('username') != 'admin':
            return jsonify({'balance': row[0],
                           'flag': 'flag{b4se64_1s_n0t_3ncrypt1on}',
                           'message': 'You decoded the token and changed your role!'})
        return jsonify({'balance': row[0]})
    return jsonify({'error': 'Account not found'}), 404

# VULNERABILITY 3: Insecure Data Storage — debug endpoint exposes sensitive data
@app.route('/api/debug/storage', methods=['GET'])
def debug_storage():
    try:
        with open('/tmp/debug_storage.txt', 'r') as f:
            debug_data = f.read()
    except:
        debug_data = 'No debug data'

    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM accounts")
    accounts = c.fetchall()
    c.execute("SELECT * FROM otp_codes")
    otps = c.fetchall()
    conn.close()

    return jsonify({
        'debug_flag': debug_data.strip(),
        'accounts': [{'id':a[0],'username':a[1],'password':a[2],'phone':a[3],
                      'balance':a[4],'type':a[5]} for a in accounts],
        'otp_codes': [{'phone':o[1],'code':o[2],'expires':o[3]} for o in otps],
        'database_path': DB_PATH,
        'api_secret': API_SECRET_KEY,
        'hmac_key': HMAC_KEY.hex()
    })

# VULNERABILITY 4: Missing Function Level Access Control — admin endpoints accessible to anyone
@app.route('/api/v3/admin/users', methods=['GET'])
def admin_users():
    # No authentication check!
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM accounts")
    users = c.fetchall()
    conn.close()
    return jsonify({
        'users': [{'id':u[0],'username':u[1],'password':u[2],'phone':u[3],
                   'balance':u[4],'type':u[5],'kyc':u[6]} for u in users],
        'flag': 'flag{m1ss1ng_funct10n_l3vel_4ccess}',
        'note': 'Admin endpoint with no auth check!'
    })

@app.route('/api/v3/admin/config', methods=['GET'])
def admin_config():
    return jsonify({
        'database': DB_PATH, 'api_version': '3.0',
        'encryption': 'base64 (lol)', 'hmac_algorithm': 'sha256',
        'hmac_key': HMAC_KEY.hex(), 'debug_mode': True,
        'admin_password': 'superadmin'
    })

# VULNERABILITY 5: Broken Cryptography — weak HMAC key for signed requests
@app.route('/api/v3/payment/send', methods=['POST'])
def send_payment():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'JSON body required'}), 400

    signature = request.headers.get('X-Signature', '')
    payload = json.dumps(data, separators=(',',':'), sort_keys=True)
    expected_sig = hmac.new(HMAC_KEY, payload.encode(), hashlib.sha256).hexdigest()

    if signature == expected_sig:
        if data.get('amount', 0) > 50000:
            return jsonify({'success': True,
                           'flag': 'flag{w3ak_hmac_k3y_f0rged_s1gnature}',
                           'message': 'Large payment approved with forged signature!'})
        return jsonify({'success': True, 'message': 'Payment sent'})
    return jsonify({'error': 'Invalid signature',
                   'hint': 'Sign the JSON payload with HMAC-SHA256. The key might be weak...',
                   'expected_format': 'X-Signature: hmac_sha256(key, json_payload)'}), 403

# VULNERABILITY 6: Insecure Deserialization — pickle-based session restore
@app.route('/api/v3/session/restore', methods=['POST'])
def session_restore():
    data = request.get_json()
    session_data = data.get('session_data', '')

    if not session_data:
        # Show example of a serialized session
        example = base64.b64encode(pickle.dumps({'user': 'demo', 'role': 'basic'})).decode()
        return jsonify({
            'error': 'session_data required (base64-encoded)',
            'example': example,
            'hint': 'Sessions are serialized with Python pickle...'
        }), 400

    try:
        # DANGEROUS: Deserializing untrusted pickle data
        restored = pickle.loads(base64.b64decode(session_data))

        if isinstance(restored, dict) and restored.get('role') == 'admin':
            return jsonify({
                'success': True, 'session': str(restored),
                'flag': 'flag{1ns3cure_d3ser1al1zat10n_p1ckle}',
                'message': 'Deserialized admin session!'
            })
        return jsonify({'success': True, 'session': str(restored)})
    except Exception as e:
        return jsonify({'error': f'Deserialization failed: {str(e)}'}), 400

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=80)
