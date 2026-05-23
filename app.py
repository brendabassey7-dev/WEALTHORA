from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from datetime import datetime, timedelta
import os

app = Flask(__name__)
app.secret_key = 'wealthora_secret_key_2024'

# Database setup
DATABASE = 'wealthora.db'

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    if not os.path.exists(DATABASE):
        conn = get_db_connection()
        c = conn.cursor()
        
        # Users table
        c.execute('''CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        
        # Investments table
        c.execute('''CREATE TABLE investments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            plan_name TEXT NOT NULL,
            amount REAL NOT NULL,
            daily_earning REAL NOT NULL,
            total_withdrawal REAL NOT NULL,
            duration INTEGER NOT NULL,
            start_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT DEFAULT 'active',
            FOREIGN KEY (user_id) REFERENCES users(id)
        )''')
        
        # Daily check-ins table
        c.execute('''CREATE TABLE check_ins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            check_in_date DATE NOT NULL,
            reward REAL NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id),
            UNIQUE(user_id, check_in_date)
        )''')
        
        conn.commit()
        conn.close()

# Investment plans
PLANS = {
    'starter': {
        'name': 'STARTER PLAN',
        'invest': 3000,
        'daily_earning': 500,
        'total_withdrawal': 40000,
        'duration': 80,
        'icon': '🥉'
    },
    'silver': {
        'name': 'SILVER PLAN',
        'invest': 5000,
        'daily_earning': 1000,
        'total_withdrawal': 80000,
        'duration': 80,
        'icon': '🥈'
    },
    'gold': {
        'name': 'GOLD PLAN',
        'invest': 10000,
        'daily_earning': 2000,
        'total_withdrawal': 160000,
        'duration': 80,
        'icon': '🏅'
    },
    'diamond': {
        'name': 'DIAMOND PLAN',
        'invest': 20000,
        'daily_earning': 3000,
        'total_withdrawal': 240000,
        'duration': 80,
        'icon': '💎'
    },
    'vip': {
        'name': 'VIP PLAN',
        'invest': 50000,
        'daily_earning': 5000,
        'total_withdrawal': 400000,
        'duration': 80,
        'icon': '👑'
    },
    'elite': {
        'name': 'ELITE PLAN',
        'invest': 100000,
        'daily_earning': 10000,
        'total_withdrawal': 800000,
        'duration': 80,
        'icon': '🔥'
    }
}

def calculate_check_in_reward(user_id):
    conn = get_db_connection()
    c = conn.cursor()
    
    # Count check-ins in last 7 days
    seven_days_ago = datetime.now() - timedelta(days=7)
    c.execute('''SELECT COUNT(*) as count FROM check_ins 
                 WHERE user_id = ? AND check_in_date >= ?''',
              (user_id, seven_days_ago.date()))
    check_in_count = c.fetchone()['count']
    conn.close()
    
    if check_in_count < 7:
        return 50  # First 7 days: ₦50
    else:
        return 100  # After 1 week: ₦100

@app.route('/')
def index():
    return render_template('index.html', plans=PLANS)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        data = request.get_json()
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')
        
        if not username or not email or not password:
            return jsonify({'success': False, 'message': 'All fields required'}), 400
        
        try:
            conn = get_db_connection()
            c = conn.cursor()
            hashed_password = generate_password_hash(password)
            c.execute('INSERT INTO users (username, email, password) VALUES (?, ?, ?)',
                      (username, email, hashed_password))
            conn.commit()
            conn.close()
            return jsonify({'success': True, 'message': 'Registration successful!'})
        except sqlite3.IntegrityError:
            return jsonify({'success': False, 'message': 'Username or email already exists'}), 400
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        
        conn = get_db_connection()
        c = conn.cursor()
        c.execute('SELECT * FROM users WHERE username = ?', (username,))
        user = c.fetchone()
        conn.close()
        
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            return jsonify({'success': True, 'message': 'Login successful!'})
        else:
            return jsonify({'success': False, 'message': 'Invalid credentials'}), 401
    
    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    c = conn.cursor()
    
    # Get user investments
    c.execute('SELECT * FROM investments WHERE user_id = ?', (session['user_id'],))
    investments = c.fetchall()
    
    # Calculate total earnings
    total_earnings = sum(inv['daily_earning'] * inv['duration'] for inv in investments)
    
    conn.close()
    
    return render_template('dashboard.html', 
                          username=session['username'],
                          investments=investments,
                          total_earnings=total_earnings)

@app.route('/invest', methods=['POST'])
def invest():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not logged in'}), 401
    
    data = request.get_json()
    plan_key = data.get('plan')
    
    if plan_key not in PLANS:
        return jsonify({'success': False, 'message': 'Invalid plan'}), 400
    
    plan = PLANS[plan_key]
    
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('''INSERT INTO investments 
                 (user_id, plan_name, amount, daily_earning, total_withdrawal, duration)
                 VALUES (?, ?, ?, ?, ?, ?)''',
              (session['user_id'], plan['name'], plan['invest'], 
               plan['daily_earning'], plan['total_withdrawal'], plan['duration']))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': f'Investment in {plan["name"]} successful!'})

@app.route('/check-in', methods=['POST'])
def check_in():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not logged in'}), 401
    
    today = datetime.now().date()
    reward = calculate_check_in_reward(session['user_id'])
    
    conn = get_db_connection()
    c = conn.cursor()
    
    try:
        c.execute('''INSERT INTO check_ins (user_id, check_in_date, reward)
                     VALUES (?, ?, ?)''',
                  (session['user_id'], today, reward))
        conn.commit()
        conn.close()
        return jsonify({'success': True, 'reward': reward, 'message': f'Check-in successful! Earned ₦{reward}'})
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({'success': False, 'message': 'Already checked in today'}), 400

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
