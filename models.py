from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    role = db.Column(db.String(10), nullable=False, default='student')  # 'teacher' or 'student'
    is_admin = db.Column(db.Boolean, default=False)
    lessons = db.relationship('Lesson', backref='author', lazy=True)
    views = db.relationship('LessonView', backref='user', lazy=True)
    ratings = db.relationship('Rating', backref='user', lazy=True)
    comments = db.relationship('Comment', backref='user', lazy=True)

class Lesson(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    filename = db.Column(db.String(300), nullable=False)
    thumbnail = db.Column(db.String(300))  # optional image thumbnail filename
    filetype = db.Column(db.String(20), nullable=False)  # pdf or video
    category = db.Column(db.String(100))  # موضوع/مستوى
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    views = db.relationship('LessonView', backref='lesson', lazy=True, cascade='all, delete-orphan')
    ratings = db.relationship('Rating', backref='lesson', lazy=True, cascade='all, delete-orphan')
    comments = db.relationship('Comment', backref='lesson', lazy=True, cascade='all, delete-orphan')

    def avg_rating(self):
        if not self.ratings:
            return None
        return sum(r.score for r in self.ratings)/len(self.ratings)

    def popularity(self):
        v = len(self.views)
        r = self.avg_rating() or 0
        return v + 2*r

class LessonView(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    lesson_id = db.Column(db.Integer, db.ForeignKey('lesson.id'), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    completed = db.Column(db.Boolean, default=False)
    duration_seconds = db.Column(db.Integer, default=0)

class Rating(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    lesson_id = db.Column(db.Integer, db.ForeignKey('lesson.id'))
    score = db.Column(db.Integer, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    lesson_id = db.Column(db.Integer, db.ForeignKey('lesson.id'))
    content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
