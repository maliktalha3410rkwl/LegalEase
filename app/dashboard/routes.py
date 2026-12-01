from flask import Blueprint, render_template
from flask_login import login_required, current_user
from app.models import Document, ChatConversation
from app.services.document_service import DOCUMENT_TYPES

dashboard_bp = Blueprint('dashboard', __name__)


@dashboard_bp.route('/')
@login_required
def index():
    # Retrieve real user metrics from DB
    total_docs = Document.query.filter_by(user_id=current_user.id).count()
    total_convs = ChatConversation.query.filter_by(user_id=current_user.id).count()
    recent_docs = Document.query.filter_by(user_id=current_user.id).order_by(Document.updated_at.desc()).limit(5).all()

    return render_template(
        'dashboard/index.html',
        total_docs=total_docs,
        total_convs=total_convs,
        recent_docs=recent_docs,
        doc_types=DOCUMENT_TYPES
    )
