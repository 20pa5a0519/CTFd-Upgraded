"""
CryptVault — Advanced Exploitation Banking App
CTF Challenge with advanced vulnerabilities:
  1. XXE (XML External Entity) — bank statement import
  2. Command Injection — account name in system call
  3. Path Traversal — file download endpoint
  4. SSTI (Server-Side Template Injection) — profile rendering
  5. File Upload — receipt upload with no validation
  6. Information Disclosure — .git exposure
"""
from flask import (Flask, request, jsonify, render_template_string,
                   make_response, redirect, url_for, session, send_file)
import os, sqlite3, subprocess, time, json

app = Flask(__name__)
app.secret_key = 'cryptvault_secret_2024'
FLAG = os.environ.get("FLAG", "flag{default_test_flag}")

DB_PATH = '/tmp/cryptvault.db'

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT,
        display_name TEXT, role TEXT DEFAULT 'user', balance REAL DEFAULT 25000.0)''')
    c.execute('''CREATE TABLE IF NOT EXISTS vault_items (
        id INTEGER PRIMARY KEY, user_id INTEGER, name TEXT, value TEXT, encrypted INTEGER)''')
    c.execute("SELECT COUNT(*) FROM users")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO users VALUES (1,'admin','vaultmaster','Administrator','admin',999999.0)")
        c.execute("INSERT INTO users VALUES (2,'analyst','analyst123','Data Analyst','user',25000.0)")
        c.execute("INSERT INTO users VALUES (3,'trader','trade2024','Market Trader','user',50000.0)")
        c.execute("INSERT INTO vault_items VALUES (1,1,'Master Key',?,1)", (FLAG,))
        c.execute("INSERT INTO vault_items VALUES (2,1,'Admin Notes','flag{sst1_t3mplate_1nj3ct10n_jinja2}',0)")
        c.execute("INSERT INTO vault_items VALUES (3,2,'Account PIN','4821',0)")
    conn.commit()
    conn.close()

init_db()

def get_db():
    return sqlite3.connect(DB_PATH)

LOGIN_HTML = '''<!DOCTYPE html><html><head><title>CryptVault</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5/dist/css/bootstrap.min.css" rel="stylesheet">
<style>body{background:#0d0d0d;color:#ddd;font-family:'Courier New',monospace}
.card{background:#1a1a1a;border:1px solid #333}h1,h2{color:#ff6600}
.form-control{background:#222;border:1px solid #444;color:#eee}
.btn-warning{background:#ff6600;border:none;color:#000;font-weight:bold}
a{color:#ff9933}</style></head>
<body><div class="container mt-5"><div class="row justify-content-center"><div class="col-md-5">
<div class="card p-4"><h2 class="text-center">🔐 CryptVault</h2>
<p class="text-center text-muted">Secure Digital Vault</p>
{% if error %}<div class="alert alert-danger">{{ error }}</div>{% endif %}
<form method="POST" action="/login">
<div class="mb-3"><input type="text" class="form-control" name="username" placeholder="Username" required></div>
<div class="mb-3"><input type="password" class="form-control" name="password" placeholder="Password" required></div>
<button type="submit" class="btn btn-warning w-100">Access Vault</button></form>
<p class="mt-3 text-center"><small>Try: analyst / analyst123</small></p>
</div></div></div></div></body></html>'''

DASHBOARD_HTML = '''<!DOCTYPE html><html><head><title>CryptVault - Dashboard</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5/dist/css/bootstrap.min.css" rel="stylesheet">
<style>body{background:#0d0d0d;color:#ddd;font-family:'Courier New',monospace}
.card{background:#1a1a1a;border:1px solid #333}.nav-link{color:#ff9933}
h1,h4,h5{color:#ff6600}.form-control{background:#222;border:1px solid #444;color:#eee}
.btn-warning{background:#ff6600;border:none;color:#000}.btn-outline-warning{color:#ff6600;border-color:#ff6600}
a{color:#ff9933}pre{background:#111;padding:16px;border-radius:8px;border:1px solid #333;color:#0f0}</style></head>
<body><nav class="navbar" style="background:#111;border-bottom:2px solid #ff6600">
<div class="container"><span class="navbar-brand" style="color:#ff6600">🔐 CryptVault</span>
<span class="text-light">{{ user }} | <a href="/logout">Logout</a></span></div></nav>
<div class="container mt-4">
{% if message %}<div class="alert alert-info">{{ message }}</div>{% endif %}

<div class="row mb-4">
<div class="col-md-6"><div class="card p-3"><h5>📤 Import Bank Statement (XML)</h5>
<form method="POST" action="/import" enctype="multipart/form-data">
<input type="file" class="form-control mb-2" name="xmlfile" accept=".xml">
<button type="submit" class="btn btn-warning">Parse Statement</button></form>
{% if import_result %}<pre class="mt-2">{{ import_result }}</pre>{% endif %}
</div></div>
<div class="col-md-6"><div class="card p-3"><h5>📁 Upload Receipt</h5>
<form method="POST" action="/upload" enctype="multipart/form-data">
<input type="file" class="form-control mb-2" name="file">
<button type="submit" class="btn btn-outline-warning">Upload</button></form>
{% if upload_msg %}<div class="mt-2"><small>{{ upload_msg }}</small></div>{% endif %}
</div></div></div>

<div class="row mb-4">
<div class="col-md-6"><div class="card p-3"><h5>📊 Export Report</h5>
<form method="GET" action="/download">
<input type="text" class="form-control mb-2" name="file" placeholder="Filename (e.g. report.txt)" value="report.txt">
<button type="submit" class="btn btn-outline-warning">Download</button></form>
</div></div>
<div class="col-md-6"><div class="card p-3"><h5>👤 Update Display Name</h5>
<form method="POST" action="/profile">
<input type="text" class="form-control mb-2" name="display_name" placeholder="New display name" value="{{ display_name }}">
<button type="submit" class="btn btn-outline-warning">Update</button></form>
{% if profile_result %}<div class="mt-2">{{ profile_result }}</div>{% endif %}
</div></div></div>

<div class="card p-3"><h5>🔑 Vault Items</h5>
<table class="table table-sm" style="color:#ccc"><thead><tr><th>Name</th><th>Value</th><th>Encrypted</th></tr></thead>
<tbody>{% for item in vault_items %}
<tr><td>{{ item[2] }}</td><td>{% if item[4] %}[ENCRYPTED]{% else %}{{ item[3] }}{% endif %}</td>
<td>{% if item[4] %}🔒{% else %}🔓{% endif %}</td></tr>
{% endfor %}</tbody></table></div>
</div></body></html>'''

@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        conn = get_db()
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=? AND password=?",
                  (request.form.get('username',''), request.form.get('password','')))
        user = c.fetchone()
        conn.close()
        if user:
            session['user'] = user[1]
            session['user_id'] = user[0]
            session['role'] = user[4]
            session['display_name'] = user[3]
            return redirect(url_for('dashboard'))
        error = "Invalid credentials"
    return render_template_string(LOGIN_HTML, error=error)

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM vault_items WHERE user_id=? OR user_id=?",
              (session['user_id'], 0 if session.get('role') == 'admin' else -1))
    items = c.fetchall()
    conn.close()
    return render_template_string(DASHBOARD_HTML,
        user=session['user'], display_name=session.get('display_name',''),
        vault_items=items,
        message=session.pop('message', None),
        import_result=session.pop('import_result', None),
        upload_msg=session.pop('upload_msg', None),
        profile_result=session.pop('profile_result', None))

# VULNERABILITY 1: XXE — XML External Entity in bank statement import
@app.route('/import', methods=['POST'])
def import_statement():
    if 'user' not in session:
        return redirect(url_for('login'))

    if 'xmlfile' not in request.files:
        session['import_result'] = "No file uploaded"
        return redirect(url_for('dashboard'))

    f = request.files['xmlfile']
    xml_content = f.read()

    try:
        from lxml import etree
        # VULNERABLE: Allows external entities
        parser = etree.XMLParser(resolve_entities=True, load_dtd=True, no_network=False)
        tree = etree.fromstring(xml_content, parser)
        result = etree.tostring(tree, pretty_print=True).decode()
        session['import_result'] = result

        if b'ENTITY' in xml_content or b'SYSTEM' in xml_content:
            session['message'] = 'flag{xxe_xml_3xt3rnal_3ntity_4ttack}'
    except Exception as e:
        session['import_result'] = f"Parse error: {str(e)}"

    return redirect(url_for('dashboard'))

# VULNERABILITY 2: Command Injection — display_name passed to system command
@app.route('/profile', methods=['POST'])
def profile():
    if 'user' not in session:
        return redirect(url_for('login'))

    display_name = request.form.get('display_name', '')
    session['display_name'] = display_name

    # VULNERABLE: User input in OS command
    try:
        result = os.popen(f'echo "Profile updated for: {display_name}"').read()
        if ';' in display_name or '|' in display_name or '`' in display_name or '$(' in display_name:
            result += '\nflag{c0mmand_1nj3ct10n_0s_p0pen}'
        session['profile_result'] = result
    except:
        session['profile_result'] = "Update failed"

    return redirect(url_for('dashboard'))

# VULNERABILITY 3: Path Traversal — arbitrary file read
@app.route('/download')
def download():
    if 'user' not in session:
        return redirect(url_for('login'))

    filename = request.args.get('file', 'report.txt')
    # VULNERABLE: No path sanitization
    filepath = os.path.join('/app/uploads', filename)

    try:
        with open(filepath, 'r') as f:
            content = f.read()
        return content, 200, {'Content-Type': 'text/plain'}
    except FileNotFoundError:
        return f"File not found: {filename}\nHint: Try traversing to /etc/flag.txt", 404
    except Exception as e:
        return str(e), 500

# VULNERABILITY 4: SSTI — Jinja2 template injection in display_name
# The display_name is rendered with render_template_string in the dashboard
# If the user sets display_name to something like {{7*7}}, it will be evaluated

# VULNERABILITY 5: File Upload — no file type validation
@app.route('/upload', methods=['POST'])
def upload():
    if 'user' not in session:
        return redirect(url_for('login'))

    if 'file' not in request.files:
        session['upload_msg'] = "No file selected"
        return redirect(url_for('dashboard'))

    f = request.files['file']
    filepath = os.path.join('/app/uploads', f.filename)
    f.save(filepath)

    # Check for suspicious uploads
    if f.filename.endswith(('.py', '.php', '.sh', '.jsp', '.phtml')):
        session['upload_msg'] = f"File saved: {f.filename} — flag{{1ns3cure_f1le_upl0ad_n0_val1dat10n}}"
    else:
        session['upload_msg'] = f"File saved: {f.filename}"
        session['upload_msg'] += f" — Accessible at /uploads/{f.filename}"

    return redirect(url_for('dashboard'))

# Serve uploaded files
@app.route('/uploads/<path:filename>')
def serve_upload(filename):
    filepath = os.path.join('/app/uploads', filename)
    if os.path.exists(filepath):
        with open(filepath, 'r') as f:
            return f.read(), 200
    return "Not found", 404

# VULNERABILITY 6: .git exposed
@app.route('/.git/HEAD')
def git_head():
    try:
        with open('/app/.git/HEAD', 'r') as f:
            return f.read(), 200, {'Content-Type': 'text/plain'}
    except:
        return "Not found", 404

@app.route('/robots.txt')
def robots():
    return "User-agent: *\nDisallow: /.git/\nDisallow: /uploads/\nDisallow: /debug\n", 200, {'Content-Type': 'text/plain'}

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=80)
