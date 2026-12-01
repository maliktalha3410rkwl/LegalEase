import json
from datetime import datetime, timezone
from flask import Blueprint, render_template, request, redirect, url_for, flash, send_file, abort, jsonify, g
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Document, AuditLog
from app.services.document_service import (
    DOCUMENT_TYPES,
    compile_document_text,
    generate_docx,
    generate_pdf
)

documents_bp = Blueprint('documents', __name__)


@documents_bp.route('/')
@login_required
def index():
    """Document Library - list user's documents with search and filtering."""
    query_str = request.args.get('q', '').strip()
    type_filter = request.args.get('type', '').strip()
    lang_filter = request.args.get('lang', '').strip()

    base_query = Document.query.filter_by(user_id=current_user.id)

    if query_str:
        base_query = base_query.filter(Document.title.ilike(f'%{query_str}%'))
    if type_filter and type_filter in DOCUMENT_TYPES:
        base_query = base_query.filter_by(document_type=type_filter)
    if lang_filter in ('en', 'ur'):
        base_query = base_query.filter_by(language=lang_filter)

    documents = base_query.order_by(Document.updated_at.desc()).all()

    return render_template(
        'documents/index.html',
        documents=documents,
        doc_types=DOCUMENT_TYPES,
        query_str=query_str,
        selected_type=type_filter,
        selected_lang=lang_filter
    )


@documents_bp.route('/generate', methods=['GET', 'POST'])
def generate():
    """Interactive Legal Document Generator."""
    selected_type = request.args.get('type', 'rental_agreement')
    doc_lang = request.args.get('doc_lang', getattr(g, 'lang', 'en'))

    if selected_type not in DOCUMENT_TYPES:
        selected_type = 'rental_agreement'

    type_info = DOCUMENT_TYPES[selected_type]
    generated_text = None
    form_data = {}

    if request.method == 'POST':
        selected_type = request.form.get('document_type', selected_type)
        doc_lang = request.form.get('document_language', doc_lang)
        type_info = DOCUMENT_TYPES.get(selected_type, DOCUMENT_TYPES['rental_agreement'])

        # Collect form fields
        for field in type_info['fields']:
            fname = field['name']
            form_data[fname] = request.form.get(fname, field.get('default', ''))

        generated_text = compile_document_text(selected_type, form_data, language=doc_lang)

    return render_template(
        'documents/generate.html',
        doc_types=DOCUMENT_TYPES,
        selected_type=selected_type,
        type_info=type_info,
        doc_lang=doc_lang,
        form_data=form_data,
        generated_text=generated_text
    )


@documents_bp.route('/save', methods=['POST'])
@login_required
def save():
    """Save generated draft into user's personal document library."""
    title = request.form.get('title', '').strip()
    doc_type = request.form.get('document_type', 'rental_agreement')
    doc_lang = request.form.get('language', 'en')
    content = request.form.get('content', '').strip()
    metadata_raw = request.form.get('metadata_json', '{}')

    if not title:
        type_name = DOCUMENT_TYPES.get(doc_type, {}).get(f'name_{doc_lang}', 'Legal Draft')
        title = f"{type_name} - {datetime.now().strftime('%Y-%m-%d')}"

    if not content:
        flash('Cannot save an empty document.', 'danger')
        return redirect(url_for('documents.generate', type=doc_type))

    doc = Document(
        user_id=current_user.id,
        title=title,
        document_type=doc_type,
        language=doc_lang,
        content=content,
        status='draft',
        metadata_json=metadata_raw
    )
    db.session.add(doc)
    db.session.commit()

    # Audit log
    try:
        log = AuditLog(user_id=current_user.id, action='CREATE_DOC', resource_type='Document', resource_id=doc.id, details=f"Created {doc_type} in {doc_lang}")
        db.session.add(log)
        db.session.commit()
    except Exception:
        db.session.rollback()

    flash('Document saved to your library successfully!', 'success')
    return redirect(url_for('documents.view', doc_id=doc.id))


@documents_bp.route('/<int:doc_id>')
@login_required
def view(doc_id):
    """View saved document draft with strict ownership check."""
    doc = Document.query.filter_by(id=doc_id, user_id=current_user.id).first_or_404()
    type_info = DOCUMENT_TYPES.get(doc.document_type, {})
    return render_template('documents/view.html', doc=doc, type_info=type_info)


@documents_bp.route('/<int:doc_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(doc_id):
    """Edit saved document draft."""
    doc = Document.query.filter_by(id=doc_id, user_id=current_user.id).first_or_404()

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '').strip()
        status = request.form.get('status', 'draft')

        if title:
            doc.title = title
        if content:
            doc.content = content
        if status in ('draft', 'finalized'):
            doc.status = status
        
        doc.updated_at = datetime.now(timezone.utc)
        db.session.commit()

        # Audit log
        try:
            log = AuditLog(user_id=current_user.id, action='UPDATE_DOC', resource_type='Document', resource_id=doc.id)
            db.session.add(log)
            db.session.commit()
        except Exception:
            db.session.rollback()

        flash('Document changes saved successfully.', 'success')
        return redirect(url_for('documents.view', doc_id=doc.id))

    return render_template('documents/edit.html', doc=doc)


@documents_bp.route('/<int:doc_id>/delete', methods=['POST'])
@login_required
def delete(doc_id):
    """Delete document draft after ownership confirmation."""
    doc = Document.query.filter_by(id=doc_id, user_id=current_user.id).first_or_404()
    db.session.delete(doc)
    db.session.commit()

    # Audit log
    try:
        log = AuditLog(user_id=current_user.id, action='DELETE_DOC', resource_type='Document', resource_id=doc_id)
        db.session.add(log)
        db.session.commit()
    except Exception:
        db.session.rollback()

    flash('Document deleted from your library.', 'info')
    return redirect(url_for('documents.index'))


@documents_bp.route('/<int:doc_id>/export/<file_format>')
@login_required
def export_file(doc_id, file_format):
    """Download saved document as PDF or Word DOCX."""
    doc = Document.query.filter_by(id=doc_id, user_id=current_user.id).first_or_404()
    safe_title = "".join(c for c in doc.title if c.isalnum() or c in (' ', '_', '-')).strip().replace(' ', '_')
    if not safe_title:
        safe_title = f"Document_{doc.id}"

    if file_format.lower() == 'docx':
        file_buffer = generate_docx(doc.title, doc.content, language=doc.language)
        return send_file(
            file_buffer,
            as_attachment=True,
            download_name=f"{safe_title}.docx",
            mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
        )
    elif file_format.lower() == 'pdf':
        file_buffer = generate_pdf(doc.title, doc.content, language=doc.language)
        return send_file(
            file_buffer,
            as_attachment=True,
            download_name=f"{safe_title}.pdf",
            mimetype='application/pdf'
        )
    else:
        abort(400, "Invalid export format. Only DOCX and PDF are supported.")


@documents_bp.route('/export-direct/<file_format>', methods=['POST'])
def export_direct(file_format):
    """Directly download drafted content without saving to database."""
    title = request.form.get('title', 'Legal_Draft').strip()
    content = request.form.get('content', '').strip()
    language = request.form.get('language', 'en')

    safe_title = "".join(c for c in title if c.isalnum() or c in (' ', '_', '-')).strip().replace(' ', '_')
    if not safe_title:
        safe_title = "LegalEase_PK_Draft"

    if file_format.lower() == 'docx':
        file_buffer = generate_docx(title, content, language=language)
        return send_file(
            file_buffer,
            as_attachment=True,
            download_name=f"{safe_title}.docx",
            mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
        )
    elif file_format.lower() == 'pdf':
        file_buffer = generate_pdf(title, content, language=language)
        return send_file(
            file_buffer,
            as_attachment=True,
            download_name=f"{safe_title}.pdf",
            mimetype='application/pdf'
        )
    else:
        abort(400, "Invalid export format.")


@documents_bp.route('/api/export/<file_format>', methods=['POST'])
def api_export(file_format):
    """Export a structured document (JSON) as PDF, DOCX or Markdown.

    Input is sanitized in app.services.structured_document before rendering.
    Returns the file on success, or a JSON error with a 4xx status.
    """
    from app.services.structured_document import export_structured

    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({'success': False, 'error': 'Request body must be JSON.'}), 400

    language = payload.get('language', getattr(g, 'lang', 'en')) if isinstance(payload, dict) else 'en'
    document = payload.get('document') if isinstance(payload, dict) else None
    if document is None:
        return jsonify({'success': False, 'error': 'Missing "document" field.'}), 400

    try:
        buffer, mimetype, ext = export_structured(document, file_format, language=language)
    except ValueError as exc:
        return jsonify({'success': False, 'error': str(exc)}), 400
    except Exception:  # noqa: BLE001 - never leak internals to the client
        return jsonify({'success': False, 'error': 'Could not generate the document. Please try again.'}), 500

    safe_title = "".join(c for c in (document.get('title') or '') if c.isalnum() or c in (' ', '_', '-')).strip().replace(' ', '_')
    safe_title = (safe_title or 'LegalEase_Document')[:80]
    return send_file(buffer, as_attachment=True, download_name=f'{safe_title}.{ext}', mimetype=mimetype)
