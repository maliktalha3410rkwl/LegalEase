import sys
from functools import wraps
from datetime import datetime, timezone
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, current_app
from flask_login import login_required, current_user
from app.extensions import db
from app.models import User, Document, DocumentTemplate, LegalResource, AuditLog, ChatConversation
from app.services.ai_service import ai_service
from app.services.document_service import DOCUMENT_TYPES

admin_bp = Blueprint('admin', __name__)


def admin_required(f):
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            abort(403)
        return f(*args, **kwargs)
    return decorated_function


@admin_bp.route('/')
@admin_required
def index():
    user_count = User.query.count()
    doc_count = Document.query.count()
    template_count = DocumentTemplate.query.count()
    resource_count = LegalResource.query.count()
    conv_count = ChatConversation.query.count()
    recent_logs = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(10).all()

    # System Diagnostics (safe, no secrets leaked)
    system_status = {
        'python_version': sys.version.split()[0],
        'db_engine': current_app.config.get('SQLALCHEMY_DATABASE_URI', '').split('://')[0],
        'ai_provider': ai_service.provider_name,
        'ai_model': ai_service.active_model_name,
        'ai_configured': ai_service.is_configured,
        'app_environment': 'Production' if not current_app.debug else 'Development'
    }

    return render_template(
        'admin/index.html',
        user_count=user_count,
        doc_count=doc_count,
        template_count=template_count,
        resource_count=resource_count,
        conv_count=conv_count,
        recent_logs=recent_logs,
        system_status=system_status
    )


@admin_bp.route('/users')
@admin_required
def users():
    all_users = User.query.order_by(User.created_at.desc()).all()
    return render_template('admin/users.html', users=all_users)


@admin_bp.route('/users/<int:user_id>/toggle-role', methods=['POST'])
@admin_required
def toggle_user_role(user_id):
    if user_id == current_user.id:
        flash('You cannot alter your own administrative role.', 'danger')
        return redirect(url_for('admin.users'))

    user = User.query.get_or_404(user_id)
    user.role = 'admin' if user.role == 'user' else 'user'
    db.session.commit()

    flash(f"User {user.email} role updated to '{user.role}'.", 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/templates', methods=['GET', 'POST'])
@admin_required
def templates():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        doc_type = request.form.get('document_type', 'rental_agreement')
        lang = request.form.get('language', 'en')
        template_content = request.form.get('template_content', '').strip()
        jurisdiction = request.form.get('jurisdiction', 'Pakistan Federal')

        if not title or not template_content:
            flash('Title and Template Content are mandatory.', 'warning')
        else:
            tmpl = DocumentTemplate(
                title=title,
                document_type=doc_type,
                language=lang,
                template_content=template_content,
                jurisdiction=jurisdiction,
                is_active=True
            )
            db.session.add(tmpl)
            db.session.commit()
            flash('New document template added successfully.', 'success')
            return redirect(url_for('admin.templates'))

    all_templates = DocumentTemplate.query.order_by(DocumentTemplate.updated_at.desc()).all()
    return render_template('admin/templates.html', templates=all_templates, doc_types=DOCUMENT_TYPES)


@admin_bp.route('/templates/<int:tmpl_id>/toggle', methods=['POST'])
@admin_required
def toggle_template(tmpl_id):
    tmpl = DocumentTemplate.query.get_or_404(tmpl_id)
    tmpl.is_active = not tmpl.is_active
    db.session.commit()
    flash(f"Template '{tmpl.title}' status toggled to {'Active' if tmpl.is_active else 'Inactive'}.", 'info')
    return redirect(url_for('admin.templates'))


@admin_bp.route('/resources', methods=['GET', 'POST'])
@admin_required
def resources():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        category = request.form.get('category', 'Contracts')
        summary = request.form.get('summary', '').strip()
        content = request.form.get('content', '').strip()
        source_url = request.form.get('source_url', '').strip()
        jurisdiction = request.form.get('jurisdiction', 'Pakistan Federal')

        if not title or not summary or not content:
            flash('Title, Summary, and Content are required.', 'warning')
        else:
            res = LegalResource(
                title=title,
                category=category,
                summary=summary,
                content=content,
                source_url=source_url or None,
                jurisdiction=jurisdiction,
                last_verified_at=datetime.now(timezone.utc),
                is_published=True
            )
            db.session.add(res)
            db.session.commit()
            flash('New legal resource published successfully.', 'success')
            return redirect(url_for('admin.resources'))

    all_resources = LegalResource.query.order_by(LegalResource.updated_at.desc()).all()
    return render_template('admin/resources.html', resources=all_resources)


@admin_bp.route('/resources/<int:res_id>/toggle', methods=['POST'])
@admin_required
def toggle_resource(res_id):
    res = LegalResource.query.get_or_404(res_id)
    res.is_published = not res.is_published
    db.session.commit()
    flash(f"Resource '{res.title}' visibility toggled.", 'info')
    return redirect(url_for('admin.resources'))
