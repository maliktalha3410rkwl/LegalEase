from flask import Blueprint, render_template, request, flash, redirect, url_for
from app.services.document_service import DOCUMENT_TYPES

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    return render_template('index.html', doc_types=DOCUMENT_TYPES)


@main_bp.route('/about')
def about():
    return render_template('about.html')


@main_bp.route('/terms')
def terms():
    return render_template('terms.html')


@main_bp.route('/privacy')
def privacy():
    return render_template('privacy.html')


@main_bp.route('/disclaimer')
def disclaimer():
    return render_template('legal_disclaimer.html')


@main_bp.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        subject = request.form.get('subject')
        message = request.form.get('message')
        if name and email and message:
            flash('Thank you for contacting LegalEase PK. Our support team has received your message.', 'success')
            return redirect(url_for('main.contact'))
        else:
            flash('Please fill in all required fields.', 'warning')
    return render_template('contact.html')
