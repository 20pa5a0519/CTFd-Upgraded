from flask import Flask, render_template, request, redirect, url_for, session
import os
import random

app = Flask(__name__)
app.secret_key = 'supersecretkey'

# Hardcoded users for demonstration/vulnerability
USERS = {
    "admin": "password123",
    "user": "user123"
}

# The Flag
FLAG = os.environ.get("FLAG", "ctf{test_flag_1234}")

@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        # VULNERABILITY: Simple hardcoded credentials check
        if username in USERS and USERS[username] == password:
            session['user'] = username
            return redirect(url_for('dashboard'))
        else:
            error = "Invalid Credentials. Try admin/password123"
    
    return render_template('login.html', error=error)

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))
    
    user = session['user']
    # If admin, show the flag
    flag_display = FLAG if user == 'admin' else "Only admin can see the flag."
    
    balance = random.randint(1000, 50000)
    
    return render_template('dashboard.html', user=user, balance=balance, flag=flag_display)

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=80)
