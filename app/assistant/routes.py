from flask import Blueprint, render_template, request, flash, g
from app.services.ai_service import ai_service
from app.services.legal_source_service import OFFICIAL_SOURCES

assistant_bp = Blueprint('assistant', __name__)

CATEGORIES = [
    ('general', 'General Pakistani Law'),
    ('tenancy', 'Rental & Tenancy Agreements'),
    ('employment', 'Employment & Labor Rights'),
    ('contracts', 'Commercial Contracts & Business'),
    ('notices', 'Legal Notices & Demands'),
    ('formalities', 'Affidavits, Stamp Paper & Registration')
]

JURISDICTIONS = [
    ('Pakistan Federal', 'Pakistan Federal (All Provinces)'),
    ('Punjab', 'Punjab (Lahore, Rawalpindi, Faisalabad, etc.)'),
    ('Sindh', 'Sindh (Karachi, Hyderabad, Sukkur, etc.)'),
    ('Khyber Pakhtunkhwa', 'Khyber Pakhtunkhwa (Peshawar, Abbottabad, etc.)'),
    ('Balochistan', 'Balochistan (Quetta, Gwadar, etc.)'),
    ('Islamabad Capital Territory', 'Islamabad Capital Territory (ICT)')
]


@assistant_bp.route('/', methods=['GET', 'POST'])
def index():
    result = None
    question = ""
    category = "general"
    jurisdiction = "Pakistan Federal"
    lang = getattr(g, 'lang', 'en')

    if request.method == 'POST':
        question = request.form.get('question', '').strip()
        category = request.form.get('category', 'general')
        jurisdiction = request.form.get('jurisdiction', 'Pakistan Federal')
        lang = request.form.get('language', getattr(g, 'lang', 'en'))

        if not question:
            flash('Please enter your legal question or situation to receive guidance.', 'warning')
        else:
            result = ai_service.ask_assistant(
                question=question,
                category=category,
                jurisdiction=jurisdiction,
                language=lang
            )

    return render_template(
        'assistant/index.html',
        result=result,
        question=question,
        selected_category=category,
        selected_jurisdiction=jurisdiction,
        selected_lang=lang,
        categories=CATEGORIES,
        jurisdictions=JURISDICTIONS,
        official_sources=OFFICIAL_SOURCES
    )
