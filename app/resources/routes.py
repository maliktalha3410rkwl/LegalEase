from flask import Blueprint, render_template, request
from app.models import LegalResource
from app.services.legal_source_service import OFFICIAL_SOURCES

resources_bp = Blueprint('resources', __name__)

RESOURCE_CATEGORIES = [
    ('All', 'All Categories / تمام زمرہ جات'),
    ('Tenancy', 'Tenancy & Rental Laws / کرایہ داری قوانین'),
    ('Employment', 'Labor & Employment Laws / ملازمت و لیبر قوانین'),
    ('Contracts', 'Commercial Contracts & Business / تجارتی معاہدات'),
    ('Notices', 'Legal Notices & Litigation / قانونی نوٹس و چارہ جوئی'),
    ('Formalities', 'Stamp Duty & Registration / اسٹامپ ڈیوٹی و رجسٹریشن')
]


@resources_bp.route('/')
def index():
    category = request.args.get('category', 'All')
    query_str = request.args.get('q', '').strip()

    base_query = LegalResource.query.filter_by(is_published=True)

    if category and category != 'All':
        base_query = base_query.filter_by(category=category)

    if query_str:
        base_query = base_query.filter(
            (LegalResource.title.ilike(f'%{query_str}%')) |
            (LegalResource.summary.ilike(f'%{query_str}%'))
        )

    resources = base_query.order_by(LegalResource.created_at.desc()).all()

    return render_template(
        'resources/index.html',
        resources=resources,
        categories=RESOURCE_CATEGORIES,
        selected_category=category,
        query_str=query_str,
        official_sources=OFFICIAL_SOURCES
    )


@resources_bp.route('/<int:resource_id>')
def detail(resource_id):
    resource = LegalResource.query.filter_by(id=resource_id, is_published=True).first_or_404()
    related = LegalResource.query.filter(
        LegalResource.is_published == True,
        LegalResource.category == resource.category,
        LegalResource.id != resource.id
    ).limit(3).all()

    return render_template('resources/detail.html', resource=resource, related=related, official_sources=OFFICIAL_SOURCES)
