import os
from flask import Flask, render_template, redirect, url_for, flash, request, send_from_directory, abort, jsonify
from config import Config
from models import db, User, Lesson, LessonView, Rating, Comment
from forms import RegisterForm, LoginForm, LessonForm, CommentForm, RatingForm
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from sqlalchemy import or_

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
login = LoginManager(app)
login.login_view = 'login'

@login.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def allowed_file(filename):
    ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
    return ext in app.config['ALLOWED_EXTENSIONS']

@app.before_first_request
def create_folders_and_db():
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'thumbnails'), exist_ok=True)
    with app.app_context():
        db.create_all()
        if not User.query.filter_by(username='admin').first():
            admin = User(username='admin', email='admin@example.com', password_hash=generate_password_hash('admin123'), role='teacher', is_admin=True)
            db.session.add(admin)
            db.session.commit()

@app.route('/')
def index():
    page = request.args.get('page', 1, type=int)
    q = request.args.get('q', '', type=str).strip()
    query = Lesson.query
    if q:
        query = query.filter(or_(Lesson.title.ilike(f'%{q}%'), Lesson.description.ilike(f'%{q}%'), Lesson.category.ilike(f'%{q}%')))
    lessons = query.order_by(Lesson.timestamp.desc()).paginate(page=page, per_page=6)
    return render_template('index.html', lessons=lessons, q=q)

@app.route('/register', methods=['GET','POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(username=form.username.data).first():
            flash('اسم المستخدم موجود، اختر آخر', 'warning')
            return redirect(url_for('register'))
        user = User(username=form.username.data, email=form.email.data,
                    password_hash=generate_password_hash(form.password.data), role=form.role.data)
        db.session.add(user)
        db.session.commit()
        flash('تم التسجيل بنجاح، يمكنك الآن الدخول', 'success')
        return redirect(url_for('login'))
    return render_template('register.html', form=form)

@app.route('/login', methods=['GET','POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and check_password_hash(user.password_hash, form.password.data):
            login_user(user)
            flash('مرحباً، تم الدخول', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('index'))
        flash('بيانات خاطئة', 'danger')
    return render_template('login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('تم الخروج', 'info')
    return redirect(url_for('index'))

@app.route('/teacher')
@login_required
def teacher_dashboard():
    if current_user.role != 'teacher':
        flash('ليس لديك صلاحية الوصول إلى لوحة المعلم', 'danger')
        return redirect(url_for('index'))
    lessons = Lesson.query.filter_by(user_id=current_user.id).order_by(Lesson.timestamp.desc()).all()
    return render_template('teacher_dashboard.html', lessons=lessons)

@app.route('/teacher/upload', methods=['GET','POST'])
@login_required
def upload_lesson():
    if current_user.role != 'teacher':
        flash('غير مسموح', 'danger')
        return redirect(url_for('index'))
    form = LessonForm()
    if form.validate_on_submit():
        file = request.files.get('file')
        thumb = request.files.get('thumbnail')
        if not file or file.filename == '':
            flash('اختر ملف PDF أو فيديو', 'warning')
            return redirect(request.url)
        if not allowed_file(file.filename):
            flash('الملف غير مسموح', 'danger')
            return redirect(request.url)
        filename = secure_filename(file.filename)
        save_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        base_name, ext = os.path.splitext(filename)
        i = 1
        while os.path.exists(save_path):
            filename = f"{base_name}_{i}{ext}"
            save_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            i += 1
        file.save(save_path)
        thumbnail_filename = None
        if thumb and thumb.filename:
            th_name = secure_filename(thumb.filename)
            th_path = os.path.join(app.config['UPLOAD_FOLDER'], 'thumbnails', th_name)
            tb_base, tb_ext = os.path.splitext(th_name)
            j = 1
            while os.path.exists(th_path):
                th_name = f"{tb_base}_{j}{tb_ext}"
                th_path = os.path.join(app.config['UPLOAD_FOLDER'], 'thumbnails', th_name)
                j += 1
            thumb.save(th_path)
            thumbnail_filename = os.path.join('thumbnails', th_name)
        filetype = 'pdf' if os.path.splitext(filename)[1].lower() == '.pdf' else 'video'
        lesson = Lesson(title=form.title.data, description=form.description.data,
                        filename=filename, filetype=filetype, author=current_user,
                        category=form.category.data or None, thumbnail=thumbnail_filename)
        db.session.add(lesson)
        db.session.commit()
        flash('تم حفظ الدرس', 'success')
        return redirect(url_for('teacher_dashboard'))
    return render_template('upload_lesson.html', form=form)

@app.route('/teacher/edit/<int:lesson_id>', methods=['GET','POST'])
@login_required
def edit_lesson(lesson_id):
    lesson = Lesson.query.get_or_404(lesson_id)
    if lesson.author != current_user:
        abort(403)
    form = LessonForm(obj=lesson)
    if form.validate_on_submit():
        lesson.title = form.title.data
        lesson.description = form.description.data
        lesson.category = form.category.data or None
        db.session.commit()
        flash('تم تحديث معلومات الدرس', 'success')
        return redirect(url_for('teacher_dashboard'))
    return render_template('edit_lesson.html', form=form, lesson=lesson)

@app.route('/teacher/delete/<int:lesson_id>', methods=['POST'])
@login_required
def delete_lesson(lesson_id):
    lesson = Lesson.query.get_or_404(lesson_id)
    if lesson.author != current_user and not current_user.is_admin:
        abort(403)
    try:
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], lesson.filename)
        if os.path.exists(file_path):
            os.remove(file_path)
        if lesson.thumbnail:
            th_path = os.path.join(app.config['UPLOAD_FOLDER'], lesson.thumbnail)
            if os.path.exists(th_path):
                os.remove(th_path)
    except Exception:
        pass
    db.session.delete(lesson)
    db.session.commit()
    flash('تم حذف الدرس', 'info')
    return redirect(url_for('teacher_dashboard'))

@app.route('/student')
@login_required
def student_dashboard():
    page = request.args.get('page', 1, type=int)
    lessons = Lesson.query.order_by(Lesson.timestamp.desc()).paginate(page=page, per_page=8)
    return render_template('student_dashboard.html', lessons=lessons)

@app.route('/lessons/<int:lesson_id>', methods=['GET','POST'])
@login_required
def view_lesson(lesson_id):
    lesson = Lesson.query.get_or_404(lesson_id)
    comment_form = CommentForm()
    rating_form = RatingForm()
    lv = LessonView(user_id=current_user.id, lesson_id=lesson.id)
    db.session.add(lv)
    db.session.commit()
    recs = []
    if lesson.category:
        recs = Lesson.query.filter(Lesson.id != lesson.id, Lesson.category==lesson.category).all()
        recs = sorted(recs, key=lambda x: x.popularity(), reverse=True)[:5]
    if comment_form.validate_on_submit() and 'comment_submit' in request.form:
        c = Comment(user_id=current_user.id, lesson_id=lesson.id, content=comment_form.content.data)
        db.session.add(c)
        db.session.commit()
        flash('تم إضافة تعليقك', 'success')
        return redirect(url_for('view_lesson', lesson_id=lesson.id))
    if rating_form.validate_on_submit() and 'rating_submit' in request.form:
        existing = Rating.query.filter_by(user_id=current_user.id, lesson_id=lesson.id).first()
        if existing:
            existing.score = rating_form.score.data
        else:
            r = Rating(user_id=current_user.id, lesson_id=lesson.id, score=rating_form.score.data)
            db.session.add(r)
        db.session.commit()
        flash('تم حفظ تقييمك', 'success')
        return redirect(url_for('view_lesson', lesson_id=lesson.id))
    return render_template('lesson_view.html', lesson=lesson, recs=recs, comment_form=comment_form, rating_form=rating_form)

@app.route('/api/complete/<int:lesson_id>', methods=['POST'])
@login_required
def api_mark_complete(lesson_id):
    lesson = Lesson.query.get_or_404(lesson_id)
    lv = LessonView.query.filter_by(user_id=current_user.id, lesson_id=lesson.id).order_by(LessonView.timestamp.desc()).first()
    if lv:
        lv.completed = True
        db.session.commit()
        return jsonify({'ok': True})
    return jsonify({'ok': False}), 400

@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename, as_attachment=False)

@app.route('/admin')
@login_required
def admin_dashboard():
    if not current_user.is_admin:
        abort(403)
    total_users = User.query.count()
    total_lessons = Lesson.query.count()
    total_views = LessonView.query.count()
    top_lessons = Lesson.query.all()
    top_lessons = sorted(top_lessons, key=lambda x: x.popularity(), reverse=True)[:8]
    return render_template('admin_dashboard.html', total_users=total_users, total_lessons=total_lessons, total_views=total_views, top_lessons=top_lessons)

@app.route('/profile')
@login_required
def profile():
    completed = LessonView.query.filter_by(user_id=current_user.id, completed=True).count()
    views = LessonView.query.filter_by(user_id=current_user.id).count()
    return render_template('profile.html', completed=completed, views=views)

if __name__ == '__main__':
    app.run(debug=True)
