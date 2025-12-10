from flask import Flask, g, jsonify, request, send_from_directory, session
import sqlite3
import os
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

BASEDIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASEDIR, 'data', 'dpi.db')

app = Flask(__name__, static_folder='.', static_url_path='')
app.secret_key = os.environ.get('FLASK_SECRET', 'dev-secret-key')


def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        db = g._database = sqlite3.connect(DB_PATH)
        db.row_factory = sqlite3.Row
    return db


def init_db():
    db = get_db()
    cur = db.cursor()
    cur.execute('''
    CREATE TABLE IF NOT EXISTS assignments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        assignee TEXT NOT NULL,
        dpi_item TEXT NOT NULL,
        assigned_at TEXT NOT NULL
    )
    ''')
    cur.execute('''
    CREATE TABLE IF NOT EXISTS verbals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        filename TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    ''')
    cur.execute('''
    CREATE TABLE IF NOT EXISTS deadlines (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        item TEXT NOT NULL,
        due_date TEXT NOT NULL
    )
    ''')
    db.commit()

    # Seed minimal data if tables empty
    cur.execute('SELECT COUNT(*) as c FROM assignments')
    if cur.fetchone()['c'] == 0:
        now = datetime.utcnow().isoformat()
        cur.executemany('INSERT INTO assignments (assignee,dpi_item,assigned_at) VALUES (?,?,?)',[
            ('Rossi','Casco','2024-10-01'),
            ('Bianchi','Guanti','2024-05-14'),
            ('Verdi','Imbracatura','2024-03-22')
        ])
    cur.execute('SELECT COUNT(*) as c FROM verbals')
    if cur.fetchone()['c'] == 0:
        cur.executemany('INSERT INTO verbals (filename,created_at) VALUES (?,?)',[
            ('Verbale_2024_001.pdf','2024-01-10'),
            ('Verbale_2023_125.pdf','2023-11-05')
        ])
    cur.execute('SELECT COUNT(*) as c FROM deadlines')
    if cur.fetchone()['c'] == 0:
        cur.executemany('INSERT INTO deadlines (item,due_date) VALUES (?,?)',[
            ('Caschi','2025-01-15'),
            ('Guanti','2025-02-10')
        ])
    db.commit()

    # users table + seed admin; ensure is_admin column exists
    cur.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL
    )
    ''')
    db.commit()
    # add is_admin column if missing
    cols = [r['name'] for r in db.execute("PRAGMA table_info(users)").fetchall()]
    if 'is_admin' not in cols:
        try:
            cur.execute('ALTER TABLE users ADD COLUMN is_admin INTEGER DEFAULT 0')
            db.commit()
        except Exception:
            pass

    cur.execute('SELECT COUNT(*) as c FROM users')
    if cur.fetchone()['c'] == 0:
        pw = generate_password_hash('admin123')
        cur.execute('INSERT INTO users (username,password_hash,is_admin) VALUES (?,?,?)', ('admin', pw, 1))
        db.commit()
    else:
        # if admin user exists but is_admin not set, ensure admin flag for 'admin' username
        try:
            cur.execute("UPDATE users SET is_admin=1 WHERE username='admin'")
            db.commit()
        except Exception:
            pass


@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()


@app.after_request
def add_cors(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
    response.headers['Access-Control-Allow-Credentials'] = 'true'
    return response


@app.route('/')
def index():
    return send_from_directory('.', 'index.html')


@app.route('/api/assignments', methods=['GET'])
def list_assignments():
    db = get_db()
    cur = db.execute('SELECT * FROM assignments ORDER BY id DESC')
    rows = [dict(r) for r in cur.fetchall()]
    return jsonify(rows)


@app.route('/api/assignments', methods=['POST'])
def create_assignment():
    # require authentication
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error':'authentication required'}), 401

    data = request.get_json() or {}
    assignee = data.get('assignee')
    dpi_item = data.get('dpi_item')
    if not assignee or not dpi_item:
        return jsonify({'error':'assignee and dpi_item required'}), 400
    now = datetime.utcnow().isoformat()
    db = get_db()
    cur = db.execute('INSERT INTO assignments (assignee,dpi_item,assigned_at) VALUES (?,?,?)', (assignee,dpi_item,now))
    db.commit()
    aid = cur.lastrowid
    row = db.execute('SELECT * FROM assignments WHERE id=?', (aid,)).fetchone()
    return jsonify(dict(row)), 201


@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    username = data.get('username')
    password = data.get('password')
    if not username or not password:
        return jsonify({'error':'username and password required'}), 400
    db = get_db()
    row = db.execute('SELECT * FROM users WHERE username=?', (username,)).fetchone()
    if not row:
        return jsonify({'error':'invalid credentials'}), 401
    if not check_password_hash(row['password_hash'], password):
        return jsonify({'error':'invalid credentials'}), 401
    session.clear()
    session['user_id'] = row['id']
    session['username'] = row['username']
    # include is_admin in session
    is_admin = row['is_admin'] if 'is_admin' in row.keys() else 0
    session['is_admin'] = bool(is_admin)
    return jsonify({'id': row['id'], 'username': row['username'], 'is_admin': bool(is_admin)})


@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'ok': True})


@app.route('/api/me', methods=['GET'])
def me():
    uid = session.get('user_id')
    if not uid:
        return jsonify(None)
    return jsonify({'id': uid, 'username': session.get('username'), 'is_admin': session.get('is_admin', False)})


def require_admin():
    uid = session.get('user_id')
    if not uid:
        return None
    if session.get('is_admin'):
        return uid
    return None


@app.route('/api/users', methods=['GET'])
def list_users():
    if not require_admin():
        return jsonify({'error':'admin required'}), 403
    db = get_db()
    rows = [dict(r) for r in db.execute('SELECT id,username,is_admin FROM users').fetchall()]
    for r in rows:
        r['is_admin'] = bool(r.get('is_admin',0))
    return jsonify(rows)


@app.route('/api/users', methods=['POST'])
def create_user():
    if not require_admin():
        return jsonify({'error':'admin required'}), 403
    data = request.get_json() or {}
    username = data.get('username')
    password = data.get('password')
    is_admin = bool(data.get('is_admin', False))
    if not username or not password:
        return jsonify({'error':'username and password required'}), 400
    pw = generate_password_hash(password)
    db = get_db()
    try:
        cur = db.execute('INSERT INTO users (username,password_hash,is_admin) VALUES (?,?,?)', (username, pw, int(is_admin)))
        db.commit()
        uid = cur.lastrowid
        row = db.execute('SELECT id,username,is_admin FROM users WHERE id=?', (uid,)).fetchone()
        return jsonify({'id': row['id'], 'username': row['username'], 'is_admin': bool(row['is_admin'])}), 201
    except sqlite3.IntegrityError:
        return jsonify({'error':'username exists'}), 400


@app.route('/api/users/<int:user_id>/password', methods=['PUT'])
def change_password(user_id):
    # allow self or admin
    uid = session.get('user_id')
    if not uid:
        return jsonify({'error':'auth required'}), 401
    if uid != user_id and not session.get('is_admin'):
        return jsonify({'error':'not allowed'}), 403
    data = request.get_json() or {}
    password = data.get('password')
    if not password:
        return jsonify({'error':'password required'}), 400
    pw = generate_password_hash(password)
    db = get_db()
    db.execute('UPDATE users SET password_hash=? WHERE id=?', (pw, user_id))
    db.commit()
    return jsonify({'ok': True})


@app.route('/api/users/<int:user_id>', methods=['DELETE'])
def delete_user(user_id):
    if not require_admin():
        return jsonify({'error':'admin required'}), 403
    db = get_db()
    db.execute('DELETE FROM users WHERE id=?', (user_id,))
    db.commit()
    return jsonify({'ok': True})

@app.route('/api/verbals', methods=['GET'])
def list_verbals():
    db = get_db()
    cur = db.execute('SELECT * FROM verbals ORDER BY id DESC')
    rows = [dict(r) for r in cur.fetchall()]
    return jsonify(rows)


@app.route('/api/verbals', methods=['POST'])
def create_verbal():
    # accept JSON filename or multipart upload handled by /api/verbals/upload
    data = request.get_json() or {}
    filename = data.get('filename')
    if not filename:
        return jsonify({'error':'filename required'}), 400
    now = datetime.utcnow().isoformat()
    db = get_db()
    cur = db.execute('INSERT INTO verbals (filename,created_at) VALUES (?,?)', (filename,now))
    db.commit()
    vid = cur.lastrowid
    row = db.execute('SELECT * FROM verbals WHERE id=?', (vid,)).fetchone()
    return jsonify(dict(row)), 201


@app.route('/api/verbals/upload', methods=['POST'])
def upload_verbal():
    # require auth
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error':'authentication required'}), 401
    if 'file' not in request.files:
        return jsonify({'error':'file required'}), 400
    f = request.files['file']
    if f.filename == '':
        return jsonify({'error':'filename empty'}), 400
    uploads = os.path.join(BASEDIR, 'data', 'uploads')
    os.makedirs(uploads, exist_ok=True)
    # secure filename (simple)
    filename = f.filename.replace('\n','_').replace('/', '_')
    path = os.path.join(uploads, filename)
    f.save(path)
    now = datetime.utcnow().isoformat()
    db = get_db()
    cur = db.execute('INSERT INTO verbals (filename,created_at) VALUES (?,?)', (filename, now))
    db.commit()
    vid = cur.lastrowid
    row = db.execute('SELECT * FROM verbals WHERE id=?', (vid,)).fetchone()
    return jsonify(dict(row)), 201


@app.route('/uploads/<path:filename>')
def serve_upload(filename):
    uploads = os.path.join(BASEDIR, 'data', 'uploads')
    return send_from_directory(uploads, filename)


@app.route('/api/deadlines', methods=['GET'])
def list_deadlines():
    db = get_db()
    cur = db.execute('SELECT * FROM deadlines ORDER BY due_date')
    rows = [dict(r) for r in cur.fetchall()]
    return jsonify(rows)


if __name__ == '__main__':
    with app.app_context():
        init_db()
    app.run(host='0.0.0.0', port=5000, debug=True)
