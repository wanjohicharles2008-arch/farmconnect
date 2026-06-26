from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import os

app = Flask(__name__)
app.secret_key = 'farmconnect_secret_key_2024'

DB_PATH = 'database.db'

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cursor = conn.cursor()

    # Add phone column if it doesn't exist
    try:
        cursor.execute('ALTER TABLE users ADD COLUMN phone TEXT')
        conn.commit()
    except:
        pass

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            phone TEXT,
            role TEXT NOT NULL
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            farmer_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            description TEXT,
            price REAL NOT NULL,
            unit TEXT NOT NULL,
            quantity REAL NOT NULL,
            location TEXT NOT NULL,
            category TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (farmer_id) REFERENCES users(id)
        )
    ''')

    conn.commit()
    conn.close()

@app.route('/')
def index():
    conn = get_db()
    products = conn.execute(
        'SELECT p.*, u.name as farmer_name FROM products p JOIN users u ON p.farmer_id = u.id ORDER BY p.created_at DESC LIMIT 6'
    ).fetchall()
    conn.close()
    return render_template('index.html', products=products)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        role = request.form['role']

        conn = get_db()
        existing = conn.execute('SELECT id FROM users WHERE email = ?', (email,)).fetchone()
        if existing:
            flash('Email already registered. Please log in.', 'error')
            conn.close()
            return redirect(url_for('register'))

        phone = request.form.get('phone', '')
        conn.execute('INSERT INTO users (name, email, password, phone, role) VALUES (?, ?, ?, ?, ?)',
                     (name, email, password, phone, role))
        conn.commit()
        conn.close()
        flash('Account created successfully! Please log in.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        conn = get_db()
        user = conn.execute('SELECT * FROM users WHERE email = ? AND password = ?',
                            (email, password)).fetchone()
        conn.close()

        if user:
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['user_role'] = user['role']
            flash(f'Welcome back, {user["name"]}!', 'success')
            return redirect(url_for('marketplace'))
        else:
            flash('Invalid email or password.', 'error')

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('index'))

@app.route('/marketplace')
def marketplace():
    category = request.args.get('category', '')
    conn = get_db()
    if category:
        products = conn.execute(
            'SELECT p.*, u.name as farmer_name, u.phone as farmer_phone FROM products p JOIN users u ON p.farmer_id = u.id WHERE p.category = ? ORDER BY p.created_at DESC',
            (category,)
        ).fetchall()
    else:
        products = conn.execute(
            'SELECT p.*, u.name as farmer_name, u.phone as farmer_phone FROM products p JOIN users u ON p.farmer_id = u.id ORDER BY p.created_at DESC'
        ).fetchall()
    conn.close()
    return render_template('marketplace.html', products=products, selected_category=category)

@app.route('/add-product', methods=['GET', 'POST'])
def add_product():
    if 'user_id' not in session or session['user_role'] != 'farmer':
        flash('Only farmers can add products. Please log in as a farmer.', 'error')
        return redirect(url_for('login'))

    if request.method == 'POST':
        name = request.form['name']
        description = request.form['description']
        price = float(request.form['price'])
        unit = request.form['unit']
        quantity = float(request.form['quantity'])
        location = request.form['location']
        category = request.form['category']

        conn = get_db()
        conn.execute(
            'INSERT INTO products (farmer_id, name, description, price, unit, quantity, location, category) VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
            (session['user_id'], name, description, price, unit, quantity, location, category)
        )
        conn.commit()
        conn.close()
        flash('Product listed successfully!', 'success')
        return redirect(url_for('marketplace'))

    return render_template('add_product.html')

@app.route('/my-products')
def my_products():
    if 'user_id' not in session or session['user_role'] != 'farmer':
        flash('Access denied.', 'error')
        return redirect(url_for('login'))

    conn = get_db()
    products = conn.execute(
        'SELECT * FROM products WHERE farmer_id = ? ORDER BY created_at DESC',
        (session['user_id'],)
    ).fetchall()
    conn.close()
    return render_template('my_products.html', products=products)

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
