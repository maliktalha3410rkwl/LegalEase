from urllib.parse import urlparse, urljoin
from flask import Blueprint, render_template, redirect, url_for, flash, request, session, g
from flask_login import login_user, logout_user, current_user, login_required
from app.extensions import db
from app.models import User, AuditLog
from app.auth.forms import LoginForm, RegistrationForm, ProfileForm, ChangePasswordForm

auth_bp = Blueprint('auth', __name__)


def is_safe_url(target):
    ref_url = urlparse(request.host_url)
    test_url = urlparse(urljoin(request.host_url, target))
    return test_url.scheme in ('http', 'https') and ref_url.netloc == test_url.netloc


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))

    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(form.password.data):
            login_user(user, remember=form.remember_me.data)
            session['lang'] = user.preferred_language

            # Log audit
            try:
                log = AuditLog(user_id=user.id, action='LOGIN', resource_type='User', resource_id=user.id, ip_address=request.remote_addr)
                db.session.add(log)
                db.session.commit()
            except Exception:
                db.session.rollback()

            flash('Welcome back to LegalEase PK!', 'success')
            next_page = request.args.get('next')
            if not next_page or not is_safe_url(next_page):
                next_page = url_for('dashboard.index')
            return redirect(next_page)
        else:
            flash('Invalid email or password. Please verify your credentials.', 'danger')

    return render_template('auth/login.html', form=form)


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))

    form = RegistrationForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = User(
            name=form.name.data.strip(),
            email=email,
            preferred_language=form.preferred_language.data,
            role='user'
        )
        user.set_password(form.password.data)
        
        try:
            db.session.add(user)
            db.session.flush()

            # Record registration in audit log
            log = AuditLog(user_id=user.id, action='REGISTER', resource_type='User', resource_id=user.id, ip_address=request.remote_addr)
            db.session.add(log)
            db.session.commit()

            login_user(user)
            session['lang'] = user.preferred_language
            flash('Account created successfully! Welcome to LegalEase PK.', 'success')
            return redirect(url_for('dashboard.index'))
        except Exception as e:
            db.session.rollback()
            flash('An error occurred during account registration. Please try again.', 'danger')

    return render_template('auth/register.html', form=form)


@auth_bp.route('/logout')
@login_required
def logout():
    try:
        log = AuditLog(user_id=current_user.id, action='LOGOUT', resource_type='User', resource_id=current_user.id, ip_address=request.remote_addr)
        db.session.add(log)
        db.session.commit()
    except Exception:
        db.session.rollback()

    logout_user()
    flash('You have been signed out safely.', 'info')
    return redirect(url_for('main.index'))


@auth_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    profile_form = ProfileForm(prefix='profile')
    password_form = ChangePasswordForm(prefix='password')

    if request.method == 'GET':
        profile_form.name.data = current_user.name
        profile_form.preferred_language.data = current_user.preferred_language

    if profile_form.submit.data and profile_form.validate_on_submit():
        current_user.name = profile_form.name.data.strip()
        current_user.preferred_language = profile_form.preferred_language.data
        session['lang'] = profile_form.preferred_language.data
        db.session.commit()
        flash('Your profile details have been updated.', 'success')
        return redirect(url_for('auth.profile'))

    if password_form.submit.data and password_form.validate_on_submit():
        if current_user.check_password(password_form.current_password.data):
            current_user.set_password(password_form.new_password.data)
            db.session.commit()
            flash('Your password has been changed successfully.', 'success')
            return redirect(url_for('auth.profile'))
        else:
            flash('Incorrect current password.', 'danger')

    return render_template('auth/profile.html', profile_form=profile_form, password_form=password_form)
