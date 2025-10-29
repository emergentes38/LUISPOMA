from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'clave_secreta_segura'  # cámbiala por algo más seguro

# --- Función para conectar con la base de datos ---
def get_db_connection():
    conn = sqlite3.connect('tareas.db')
    conn.row_factory = sqlite3.Row
    return conn

# --- Crear tablas si no existen ---
def init_db():
    conn = get_db_connection()
    conn.execute('''CREATE TABLE IF NOT EXISTS users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        username TEXT UNIQUE NOT NULL,
                        password_hash TEXT NOT NULL,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )''')
    conn.execute('''CREATE TABLE IF NOT EXISTS tasks (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        title TEXT NOT NULL,
                        description TEXT,
                        completed BOOLEAN DEFAULT 0,
                        user_id INTEGER,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY(user_id) REFERENCES users(id)
                    )''')
    conn.commit()
    conn.close()

# Inicializar base de datos al iniciar la app
init_db()

# --- Ruta principal ---
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('login.html')

# --- Registro de usuario ---
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        password_hash = generate_password_hash(password)
        conn = get_db_connection()
        try:
            conn.execute('INSERT INTO users (username, password_hash) VALUES (?, ?)',
                         (username, password_hash))
            conn.commit()
            flash('Registro exitoso. ¡Ahora puedes iniciar sesión!', 'success')
            return redirect(url_for('login'))
        except:
            flash('El nombre de usuario ya existe.', 'danger')
        finally:
            conn.close()
    return render_template('register.html')

# --- Inicio de sesión ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()
        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            return redirect(url_for('dashboard'))
        flash('Usuario o contraseña incorrectos.', 'danger')
    return render_template('login.html')

# --- Cerrar sesión ---
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# --- Panel de tareas ---
@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()

    # Crear nueva tarea
    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        conn.execute('INSERT INTO tasks (title, description, user_id) VALUES (?, ?, ?)',
                     (title, description, session['user_id']))
        conn.commit()

    # Mostrar tareas del usuario
    tasks = conn.execute('SELECT * FROM tasks WHERE user_id = ?', (session['user_id'],)).fetchall()
    conn.close()
    return render_template('dashboard.html', tasks=tasks)

# --- Editar, completar o eliminar ---
@app.route('/edit/<int:id>', methods=['POST'])
def edit_task(id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    title = request.form.get('title', '').strip()
    description = request.form.get('description', '').strip()
    if not title:
        flash('El título no puede estar vacío.', 'danger')
        return redirect(url_for('dashboard'))
    conn = get_db_connection()
    # Asegurar que la tarea pertenece al usuario
    task = conn.execute('SELECT id FROM tasks WHERE id = ? AND user_id = ?', (id, session['user_id'])).fetchone()
    if not task:
        conn.close()
        flash('Tarea no encontrada o sin permisos.', 'danger')
        return redirect(url_for('dashboard'))
    conn.execute('UPDATE tasks SET title = ?, description = ? WHERE id = ?', (title, description, id))
    conn.commit()
    conn.close()
    flash('Tarea actualizada correctamente.', 'success')
    return redirect(url_for('dashboard'))

@app.route('/complete/<int:id>')
def complete_task(id):
    conn = get_db_connection()
    conn.execute('UPDATE tasks SET completed = 1 WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('dashboard'))

@app.route('/delete/<int:id>')
def delete_task(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM tasks WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('dashboard'))

if __name__ == '__main__':
    app.run(debug=True)