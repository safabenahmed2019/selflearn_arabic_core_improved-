from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, TextAreaField, SelectField, IntegerField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional, NumberRange

class RegisterForm(FlaskForm):
    username = StringField('اسم المستخدم', validators=[DataRequired(), Length(3,64)])
    email = StringField('البريد الإلكتروني', validators=[DataRequired(), Email()])
    password = PasswordField('كلمة المرور', validators=[DataRequired(), Length(6,128)])
    password2 = PasswordField('تأكيد كلمة المرور', validators=[DataRequired(), EqualTo('password')])
    role = SelectField('دورك', choices=[('student','تلميذ'), ('teacher','معلم')], validators=[DataRequired()])
    submit = SubmitField('تسجيل')

class LoginForm(FlaskForm):
    username = StringField('اسم المستخدم', validators=[DataRequired()])
    password = PasswordField('كلمة المرور', validators=[DataRequired()])
    submit = SubmitField('دخول')

class LessonForm(FlaskForm):
    title = StringField('عنوان الدرس', validators=[DataRequired(), Length(max=200)])
    description = TextAreaField('وصف (اختياري)', validators=[Optional()])
    category = StringField('الموضوع / المستوى', validators=[Optional(), Length(max=100)])
    submit = SubmitField('حفظ')

class CommentForm(FlaskForm):
    content = TextAreaField('تعليقك', validators=[DataRequired(), Length(max=1000)])
    submit = SubmitField('إرسال')

class RatingForm(FlaskForm):
    score = IntegerField('تقييم (1-5)', validators=[DataRequired(), NumberRange(min=1,max=5)])
    submit = SubmitField('تقييم')
