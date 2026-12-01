import re
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SelectField, SubmitField
from wtforms.validators import DataRequired, Length, EqualTo, ValidationError, Regexp
from app.models import User

EMAIL_REGEX = r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$'


class LoginForm(FlaskForm):
    email = StringField('Email Address', validators=[
        DataRequired(message='Please enter your email.'),
        Regexp(EMAIL_REGEX, message='Please enter a valid email address.')
    ])
    password = PasswordField('Password', validators=[
        DataRequired(message='Please enter your password.')
    ])
    remember_me = BooleanField('Remember Me')
    submit = SubmitField('Sign In')


class RegistrationForm(FlaskForm):
    name = StringField('Full Name', validators=[
        DataRequired(message='Please enter your full name.'),
        Length(min=2, max=100, message='Name must be between 2 and 100 characters.')
    ])
    email = StringField('Email Address', validators=[
        DataRequired(message='Please enter your email.'),
        Regexp(EMAIL_REGEX, message='Please enter a valid email address.'),
        Length(max=120)
    ])
    preferred_language = SelectField('Preferred Language', choices=[
        ('en', 'English'),
        ('ur', 'اردو (Urdu)')
    ], default='en')
    password = PasswordField('Password', validators=[
        DataRequired(message='Please enter a password.'),
        Length(min=8, message='Password must be at least 8 characters long.')
    ])
    confirm_password = PasswordField('Confirm Password', validators=[
        DataRequired(message='Please confirm your password.'),
        EqualTo('password', message='Passwords must match.')
    ])
    terms_accepted = BooleanField('I agree to the Legal Disclaimer and Terms of Service', validators=[
        DataRequired(message='You must accept the terms and legal disclaimer to proceed.')
    ])
    submit = SubmitField('Create Account')

    def validate_email(self, email):
        user = User.query.filter_by(email=email.data.strip().lower()).first()
        if user:
            raise ValidationError('An account with this email already exists. Please sign in.')


class ProfileForm(FlaskForm):
    name = StringField('Full Name', validators=[
        DataRequired(message='Name is required.'),
        Length(min=2, max=100)
    ])
    preferred_language = SelectField('Preferred Language', choices=[
        ('en', 'English'),
        ('ur', 'اردو (Urdu)')
    ])
    submit = SubmitField('Update Profile')


class ChangePasswordForm(FlaskForm):
    current_password = PasswordField('Current Password', validators=[
        DataRequired(message='Please enter your current password.')
    ])
    new_password = PasswordField('New Password', validators=[
        DataRequired(message='Please enter a new password.'),
        Length(min=8, message='New password must be at least 8 characters.')
    ])
    confirm_new_password = PasswordField('Confirm New Password', validators=[
        DataRequired(message='Please confirm your new password.'),
        EqualTo('new_password', message='New passwords must match.')
    ])
    submit = SubmitField('Change Password')
