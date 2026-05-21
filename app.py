"""
Cloud-Based Placement Preparation & Resume Hosting Portal
Flask Backend — Main Application Entry Point
"""

from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import boto3
import pymysql
import os
import uuid
import hashlib
from datetime import datetime
from werkzeug.utils import secure_filename
from functools import wraps

# ── Load AWS Config ──────────────────────────────────────────
import aws_config as cfg

app = Flask(__name__)
app.secret_key = cfg.SECRET_KEY

ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx', 'txt', 'png', 'jpg', 'jpeg'}

# ── AWS S3 Client ─────────────────────────────────────────────
def get_s3():
    return boto3.client(
        's3',
        aws_access_key_id=cfg.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=cfg.AWS_SECRET_ACCESS_KEY,
        region_name=cfg.AWS_REGION
    )

# ── MySQL Connection ──────────────────────────────────────────
def get_db():
    return pymysql.connect(
        host=cfg.DB_HOST,
        port=cfg.DB_PORT,
        user=cfg.DB_USER,
        password=cfg.DB_PASSWORD,
        database=cfg.DB_NAME,
        cursorclass=pymysql.cursors.DictCursor
    )

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ── Auth Decorator ─────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to continue.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('is_admin'):
            flash('Admin access required.', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

# ══════════════════════════════════════════════════════════════
#   PUBLIC ROUTES — Static Landing Pages (Member 1 - Module 1)
# ══════════════════════════════════════════════════════════════

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/services')
def services():
    return render_template('services.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

# ══════════════════════════════════════════════════════════════
#   AUTH ROUTES
# ══════════════════════════════════════════════════════════════

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name     = request.form['name']
        email    = request.form['email']
        password = hash_password(request.form['password'])
        branch   = request.form['branch']
        year     = request.form['year']
        try:
            db = get_db()
            with db.cursor() as cur:
                cur.execute(
                    "INSERT INTO users (name, email, password, branch, year) VALUES (%s,%s,%s,%s,%s)",
                    (name, email, password, branch, year)
                )
            db.commit()
            db.close()
            flash('Account created! Please login.', 'success')
            return redirect(url_for('login'))
        except pymysql.IntegrityError:
            flash('Email already registered.', 'danger')
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email    = request.form['email']
        password = hash_password(request.form['password'])

        # Admin check
        if email == cfg.ADMIN_USERNAME and request.form['password'] == cfg.ADMIN_PASSWORD:
            session['is_admin'] = True
            session['user_name'] = 'Admin'
            return redirect(url_for('admin_dashboard'))

        try:
            db = get_db()
            with db.cursor() as cur:
                cur.execute("SELECT * FROM users WHERE email=%s AND password=%s", (email, password))
                user = cur.fetchone()
            db.close()
            if user:
                session['user_id']   = user['id']
                session['user_name'] = user['name']
                session['user_email']= user['email']
                return redirect(url_for('dashboard'))
            else:
                flash('Invalid credentials.', 'danger')
        except Exception as e:
            flash(f'DB Error: {e}', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))

# ══════════════════════════════════════════════════════════════
#   STUDENT DASHBOARD
# ══════════════════════════════════════════════════════════════

@app.route('/dashboard')
@login_required
def dashboard():
    db = get_db()
    with db.cursor() as cur:
        cur.execute("SELECT * FROM uploads WHERE user_id=%s ORDER BY uploaded_at DESC LIMIT 10", (session['user_id'],))
        my_files = cur.fetchall()
        cur.execute("SELECT * FROM users WHERE id=%s", (session['user_id'],))
        user = cur.fetchone()
    db.close()
    return render_template('dashboard.html', files=my_files, user=user)

# ══════════════════════════════════════════════════════════════
#   FILE UPLOAD (Member 2 - Module 3)
# ══════════════════════════════════════════════════════════════

@app.route('/upload', methods=['GET', 'POST'])
@login_required
def upload_file():
    if request.method == 'POST':
        file      = request.files.get('file')
        file_type = request.form.get('file_type', 'other')  # resume / notes / other
        desc      = request.form.get('description', '')

        if not file or file.filename == '':
            flash('No file selected.', 'warning')
            return redirect(request.url)

        if not allowed_file(file.filename):
            flash('File type not allowed.', 'danger')
            return redirect(request.url)

        filename  = secure_filename(file.filename)
        unique_key = f"{file_type}/{session['user_id']}/{uuid.uuid4()}_{filename}"

        # Choose bucket based on type
        bucket = cfg.S3_RESUME_BUCKET if file_type == 'resume' else cfg.S3_NOTES_BUCKET

        try:
            s3 = get_s3()
            s3.upload_fileobj(
                file,
                bucket,
                unique_key,
                ExtraArgs={'ContentType': file.content_type}
            )
            file_url = f"https://{bucket}.s3.{cfg.AWS_REGION}.amazonaws.com/{unique_key}"

            db = get_db()
            with db.cursor() as cur:
                cur.execute(
                    "INSERT INTO uploads (user_id, filename, file_type, s3_key, s3_url, description) VALUES (%s,%s,%s,%s,%s,%s)",
                    (session['user_id'], filename, file_type, unique_key, file_url, desc)
                )
            db.commit()
            db.close()
            flash('File uploaded successfully!', 'success')
            return redirect(url_for('dashboard'))
        except Exception as e:
            flash(f'Upload failed: {e}', 'danger')

    return render_template('upload.html')

# ══════════════════════════════════════════════════════════════
#   RESUME HOSTING — public URL (Member 2 - Module 4)
# ══════════════════════════════════════════════════════════════

@app.route('/resume/<int:user_id>')
def view_resume(user_id):
    db = get_db()
    with db.cursor() as cur:
        cur.execute(
            "SELECT u.*, us.name, us.branch, us.year FROM uploads u JOIN users us ON u.user_id=us.id "
            "WHERE u.user_id=%s AND u.file_type='resume' ORDER BY u.uploaded_at DESC LIMIT 1",
            (user_id,)
        )
        resume = cur.fetchone()
    db.close()
    if not resume:
        flash('No resume found for this user.', 'warning')
        return redirect(url_for('home'))
    return render_template('resume_view.html', resume=resume)

# ══════════════════════════════════════════════════════════════
#   NOTES SHARING (Member 3 - Module 5)
# ══════════════════════════════════════════════════════════════

@app.route('/notes')
def notes():
    db = get_db()
    with db.cursor() as cur:
        cur.execute(
            "SELECT u.*, us.name, us.branch FROM uploads u JOIN users us ON u.user_id=us.id "
            "WHERE u.file_type='notes' ORDER BY u.uploaded_at DESC"
        )
        all_notes = cur.fetchall()
    db.close()
    return render_template('notes.html', notes=all_notes)

# ══════════════════════════════════════════════════════════════
#   PORTFOLIO (Member 1 - Module 2)
# ══════════════════════════════════════════════════════════════

@app.route('/portfolio/<int:user_id>')
def portfolio(user_id):
    db = get_db()
    with db.cursor() as cur:
        cur.execute("SELECT * FROM users WHERE id=%s", (user_id,))
        user = cur.fetchone()
        cur.execute("SELECT * FROM uploads WHERE user_id=%s AND file_type='resume' LIMIT 1", (user_id,))
        resume = cur.fetchone()
        cur.execute("SELECT * FROM portfolio_info WHERE user_id=%s", (user_id,))
        pinfo = cur.fetchone()
    db.close()
    if not user:
        return "User not found", 404
    return render_template('portfolio.html', user=user, resume=resume, pinfo=pinfo)

@app.route('/portfolio/edit', methods=['GET', 'POST'])
@login_required
def edit_portfolio():
    db = get_db()
    if request.method == 'POST':
        skills   = request.form.get('skills', '')
        projects = request.form.get('projects', '')
        linkedin = request.form.get('linkedin', '')
        github   = request.form.get('github', '')
        bio      = request.form.get('bio', '')
        with db.cursor() as cur:
            cur.execute(
                "INSERT INTO portfolio_info (user_id,skills,projects,linkedin,github,bio) "
                "VALUES (%s,%s,%s,%s,%s,%s) ON DUPLICATE KEY UPDATE "
                "skills=%s,projects=%s,linkedin=%s,github=%s,bio=%s",
                (session['user_id'],skills,projects,linkedin,github,bio,
                 skills,projects,linkedin,github,bio)
            )
        db.commit()
        flash('Portfolio updated!', 'success')
        return redirect(url_for('portfolio', user_id=session['user_id']))
    with db.cursor() as cur:
        cur.execute("SELECT * FROM portfolio_info WHERE user_id=%s", (session['user_id'],))
        pinfo = cur.fetchone()
    db.close()
    return render_template('edit_portfolio.html', pinfo=pinfo)

# ══════════════════════════════════════════════════════════════
#   ADMIN PANEL (Member 4 - Module 8)
# ══════════════════════════════════════════════════════════════

@app.route('/admin')
@admin_required
def admin_dashboard():
    db = get_db()
    with db.cursor() as cur:
        cur.execute("SELECT COUNT(*) as c FROM users")
        user_count = cur.fetchone()['c']
        cur.execute("SELECT COUNT(*) as c FROM uploads")
        file_count = cur.fetchone()['c']
        cur.execute(
            "SELECT u.*, us.name, us.email FROM uploads u JOIN users us ON u.user_id=us.id "
            "ORDER BY u.uploaded_at DESC LIMIT 20"
        )
        recent_uploads = cur.fetchall()
        cur.execute("SELECT * FROM users ORDER BY created_at DESC")
        all_users = cur.fetchall()
    db.close()
    return render_template('admin_dashboard.html',
        user_count=user_count,
        file_count=file_count,
        recent_uploads=recent_uploads,
        all_users=all_users
    )

@app.route('/admin/delete_file/<int:file_id>', methods=['POST'])
@admin_required
def admin_delete_file(file_id):
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute("SELECT * FROM uploads WHERE id=%s", (file_id,))
            f = cur.fetchone()
        if f:
            bucket = cfg.S3_RESUME_BUCKET if f['file_type'] == 'resume' else cfg.S3_NOTES_BUCKET
            get_s3().delete_object(Bucket=bucket, Key=f['s3_key'])
            with db.cursor() as cur:
                cur.execute("DELETE FROM uploads WHERE id=%s", (file_id,))
            db.commit()
            flash('File deleted.', 'success')
    except Exception as e:
        flash(f'Error: {e}', 'danger')
    db.close()
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/delete_user/<int:user_id>', methods=['POST'])
@admin_required
def admin_delete_user(user_id):
    db = get_db()
    with db.cursor() as cur:
        cur.execute("DELETE FROM uploads WHERE user_id=%s", (user_id,))
        cur.execute("DELETE FROM users WHERE id=%s", (user_id,))
    db.commit()
    db.close()
    flash('User removed.', 'success')
    return redirect(url_for('admin_dashboard'))

# ══════════════════════════════════════════════════════════════
#   BACKUP TRIGGER (Member 4 - Module 7)
# ══════════════════════════════════════════════════════════════

@app.route('/admin/backup', methods=['POST'])
@admin_required
def trigger_backup():
    try:
        import backup
        backup.run_backup()
        flash('Backup completed successfully!', 'success')
    except Exception as e:
        flash(f'Backup failed: {e}', 'danger')
    return redirect(url_for('admin_dashboard'))

# ══════════════════════════════════════════════════════════════

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
