"""
LegacyCore — Legacy Banking System
CTF Challenge covering miscellaneous vulnerabilities:
  1. Default Credentials (admin:admin, root:toor)
  2. Directory Listing (/uploads/ is listable)
  3. LFI (Local File Inclusion)
  4. Cookie Tampering (Base64 role cookie)
  5. Hidden Endpoints (via robots.txt)
  6. HTTP Header Injection
"""
from flask import (Flask, request, jsonify, render_template_string,
                   make_response, redirect, url_for, session)
import os, json, base64, time

app = Flask(__name__)
app.secret_key = 'legacy_core_old_secret'
FLAG = os.environ.get("FLAG", "flag{default_test_flag}")

# Default credentials database
USERS = {
    'admin': {'password': 'admin', 'role': 'admin', 'name': 'System Admin'},
    'root': {'password': 'toor', 'role': 'root', 'name': 'Root User'},
    'user': {'password': 'user123', 'role': 'user', 'name': 'Demo User'},
    'operator': {'password': 'operator', 'role': 'operator', 'name': 'Operator'},
}

LOGIN_HTML = '''<!DOCTYPE html><html><head><title>LegacyCore Banking</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5/dist/css/bootstrap.min.css" rel="stylesheet">
<style>body{background:#1b1b2f;color:#c8c8c8;font-family:'Courier New',monospace}
.card{background:#162447;border:1px solid #1f4068}h2{color:#e43f5a}
.form-control{background:#1f4068;border:1px solid #1b3a5c;color:#eee}
.btn-danger{background:#e43f5a;border:none}a{color:#1b9aaa}</style></head>
<body><div class="container mt-5"><div class="row justify-content-center"><div class="col-md-5">
<div class="card p-4"><h2 class="text-center">🏛️ LegacyCore</h2>
<p class="text-center text-muted">Legacy Banking Management System v1.2</p>
{% if error %}<div class="alert alert-danger">{{ error }}</div>{% endif %}
<form method="POST">
<div class="mb-3"><input type="text" class="form-control" name="username" placeholder="Username" required></div>
<div class="mb-3"><input type="password" class="form-control" name="password" placeholder="Password" required></div>
<button type="submit" class="btn btn-danger w-100">Login</button></form>
<p class="mt-3 text-center"><small>Default system... might have default creds 🤔</small></p>
</div></div></div></div></body></html>'''

DASHBOARD_HTML = '''<!DOCTYPE html><html><head><title>LegacyCore - Dashboard</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5/dist/css/bootstrap.min.css" rel="stylesheet">
<style>body{background:#1b1b2f;color:#c8c8c8;font-family:'Courier New',monospace}
.card{background:#162447;border:1px solid #1f4068}h1,h4,h5{color:#e43f5a}
.table{color:#ccc}a{color:#1b9aaa}pre{background:#111;padding:16px;border-radius:8px;color:#0f0}
.form-control{background:#1f4068;border:1px solid #1b3a5c;color:#eee}
.btn-outline-danger{color:#e43f5a;border-color:#e43f5a}</style></head>
<body><nav class="navbar" style="background:#162447;border-bottom:2px solid #e43f5a">
<div class="container"><span class="navbar-brand" style="color:#e43f5a">🏛️ LegacyCore</span>
<span class="text-light">{{ user }} ({{ role }}) | <a href="/logout">Logout</a></span></div></nav>
<div class="container mt-4">
{% if flag %}<div class="alert alert-warning">🚩 {{ flag }}</div>{% endif %}
{% if message %}<div class="alert alert-info">{{ message }}</div>{% endif %}

<div class="row mb-4">
<div class="col-md-6"><div class="card p-3"><h5>📄 View Page</h5>
<form method="GET" action="/page">
<div class="input-group"><input type="text" class="form-control" name="file" placeholder="page name (e.g. about)" value="about">
<button class="btn btn-outline-danger">Load</button></div></form>
{% if page_content %}<pre class="mt-3">{{ page_content }}</pre>{% endif %}
</div></div>
<div class="col-md-6"><div class="card p-3"><h5>📋 System Information</h5>
<table class="table table-sm"><tbody>
<tr><td>Server</td><td>LegacyCore v1.2</td></tr>
<tr><td>User</td><td>{{ user }}</td></tr>
<tr><td>Role</td><td>{{ role }}</td></tr>
<tr><td>Session</td><td><code>{{ session_cookie | truncate(40) }}</code></td></tr>
</tbody></table>
<small class="text-muted">Your role is stored in a cookie called "user_role"</small>
</div></div></div>

<div class="row mb-4">
<div class="col-md-6"><div class="card p-3"><h5>📂 File Browser</h5>
<a href="/uploads/" class="btn btn-outline-danger">Browse Uploads</a>
<a href="/robots.txt" class="btn btn-outline-danger">robots.txt</a>
</div></div>
<div class="col-md-6"><div class="card p-3"><h5>🔧 Custom Header</h5>
<form method="POST" action="/set-header">
<div class="mb-2"><input type="text" class="form-control" name="header_name" placeholder="Header name"></div>
<div class="mb-2"><input type="text" class="form-control" name="header_value" placeholder="Header value"></div>
<button type="submit" class="btn btn-outline-danger">Set Response Header</button></form>
</div></div></div>

{% if role == 'admin' or role == 'root' %}
<div class="card p-3"><h5>🔑 Admin Panel</h5>
<p>Congratulations on accessing the admin panel!</p>
<table class="table table-sm"><thead><tr><th>User</th><th>Password</th><th>Role</th></tr></thead>
<tbody>{% for u, d in users.items() %}
<tr><td>{{ u }}</td><td>{{ d.password }}</td><td>{{ d.role }}</td></tr>
{% endfor %}</tbody></table><p>🚩 Flag: {{ admin_flag }}</p></div>
{% endif %}
</div></body></html>'''

UPLOADS_HTML = '''<!DOCTYPE html><html><head><title>LegacyCore - Uploads</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5/dist/css/bootstrap.min.css" rel="stylesheet">
<style>body{background:#1b1b2f;color:#c8c8c8;font-family:'Courier New',monospace}
.card{background:#162447;border:1px solid #1f4068}a{color:#1b9aaa}h3{color:#e43f5a}</style></head>
<body><div class="container mt-4"><h3>📂 /uploads/</h3>
<div class="card p-3"><table class="table" style="color:#ccc">
<thead><tr><th>Filename</th><th>Size</th></tr></thead><tbody>
{% for f in files %}
<tr><td><a href="/uploads/{{ f.name }}">{{ f.name }}</a></td><td>{{ f.size }} bytes</td></tr>
{% endfor %}</tbody></table></div>
<a href="/dashboard" class="mt-3 d-block">← Back to Dashboard</a>
</div></body></html>'''

@app.route('/')
def index():
    return redirect(url_for('login'))

# VULNERABILITY 1: Default Credentials
@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')
        if username in USERS and USERS[username]['password'] == password:
            session['user'] = username
            session['role'] = USERS[username]['role']
            resp = make_response(redirect(url_for('dashboard')))
            # VULNERABILITY 4: Role stored in Base64 cookie (client-side)
            role_cookie = base64.b64encode(json.dumps({
                'username': username, 'role': USERS[username]['role'],
                'name': USERS[username]['name']
            }).encode()).decode()
            resp.set_cookie('user_role', role_cookie)
            return resp
        error = "Invalid credentials"
    return render_template_string(LOGIN_HTML, error=error)

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))

    # VULNERABILITY 4: Read role from cookie (can be tampered)
    role = session.get('role', 'user')
    role_cookie = request.cookies.get('user_role', '')
    if role_cookie:
        try:
            cookie_data = json.loads(base64.b64decode(role_cookie).decode())
            role = cookie_data.get('role', role)
        except:
            pass

    flag_display = None
    admin_flag = None

    # VULNERABILITY 1: Default creds flag
    if session.get('user') in ('admin', 'root'):
        flag_display = 'flag{d3fault_cr3dent1als_adm1n_acc3ss}'
        admin_flag = FLAG

    # VULNERABILITY 4: Cookie tampering flag
    if role in ('admin', 'root') and session.get('user') not in ('admin', 'root'):
        flag_display = 'flag{c00kie_t4mper1ng_r0le_escalat10n}'

    return render_template_string(DASHBOARD_HTML,
        user=session['user'], role=role, flag=flag_display, admin_flag=admin_flag,
        session_cookie=role_cookie, users=USERS,
        page_content=session.pop('page_content', None),
        message=session.pop('message', None))

# VULNERABILITY 3: LFI — Local File Inclusion
@app.route('/page')
def page():
    if 'user' not in session:
        return redirect(url_for('login'))

    filename = request.args.get('file', 'about')
    # VULNERABLE: No path sanitization at all
    filepath = filename

    # Try to read the file with various base paths
    for base in ['/app/pages/', '/app/', '/']:
        try:
            full_path = base + filepath
            with open(full_path, 'r') as f:
                content = f.read()
            session['page_content'] = content
            return redirect(url_for('dashboard'))
        except:
            continue

    session['page_content'] = f"Page not found: {filename}\nHint: try ../../../../etc/flag.txt"
    return redirect(url_for('dashboard'))

# VULNERABILITY 2: Directory Listing
@app.route('/uploads/')
def uploads_listing():
    upload_dir = '/app/uploads'
    try:
        files = []
        for f in os.listdir(upload_dir):
            filepath = os.path.join(upload_dir, f)
            if os.path.isfile(filepath):
                files.append({'name': f, 'size': os.path.getsize(filepath)})
        return render_template_string(UPLOADS_HTML, files=files)
    except:
        return "Directory not found", 404

@app.route('/uploads/<path:filename>')
def serve_upload(filename):
    filepath = os.path.join('/app/uploads', filename)
    if os.path.exists(filepath):
        with open(filepath, 'r') as f:
            return f.read(), 200, {'Content-Type': 'text/plain'}
    return "Not found", 404

# VULNERABILITY 5: Hidden Endpoints revealed in robots.txt
@app.route('/robots.txt')
def robots():
    return """User-agent: *
Disallow: /secret-admin/
Disallow: /internal/backup
Disallow: /debug-console
Disallow: /uploads/
Disallow: /.env
""", 200, {'Content-Type': 'text/plain'}

@app.route('/secret-admin/')
def secret_admin():
    return jsonify({
        'secret': True,
        'flag': 'flag{h1dden_3ndpo1nt_r0bots_txt}',
        'message': 'You found the hidden admin panel via robots.txt!',
        'users': {u: d['password'] for u, d in USERS.items()},
        'server_key': app.secret_key
    })

@app.route('/internal/backup')
def internal_backup():
    return jsonify({
        'backup_status': 'available',
        'database_dump': True,
        'credentials': {u: d['password'] for u, d in USERS.items()},
        'flag': 'flag{1nternal_b4ckup_3xp0sed}'
    })

@app.route('/.env')
def env_file():
    return """DB_HOST=localhost
DB_USER=root
DB_PASS=toor
SECRET_KEY=legacy_core_old_secret
ADMIN_PASSWORD=admin
API_KEY=ak_legacy_super_old_key
FLAG=""" + FLAG + "\n", 200, {'Content-Type': 'text/plain'}

# VULNERABILITY 6: HTTP Header Injection
@app.route('/set-header', methods=['POST'])
def set_header():
    if 'user' not in session:
        return redirect(url_for('login'))

    header_name = request.form.get('header_name', '')
    header_value = request.form.get('header_value', '')

    if header_name and header_value:
        resp = make_response(redirect(url_for('dashboard')))
        # VULNERABLE: No sanitization of header name/value
        resp.headers[header_name] = header_value

        if '\r\n' in header_value or '\n' in header_value:
            session['message'] = 'flag{http_h3ader_1nj3ct10n_crlf}'
        else:
            session['message'] = f'Header {header_name} set successfully'
        return resp

    session['message'] = 'Please provide both header name and value'
    return redirect(url_for('dashboard'))

@app.route('/logout')
def logout():
    session.clear()
    resp = make_response(redirect(url_for('login')))
    resp.delete_cookie('user_role')
    return resp

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=80)
