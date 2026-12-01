"""Tests for the structured document sanitizer, renderers and export API."""
import io
import pytest

from app.services.structured_document import (
    sanitize_document,
    sanitize_text,
    to_markdown,
    to_plain_text,
    export_structured,
)


SAMPLE = {
    'title': 'Quarterly Review',
    'metadata': {'Client': 'Ali & Co'},
    'sections': [
        {'heading': 'Summary', 'body': 'First paragraph.\n\nSecond paragraph.', 'bullets': ['alpha', 'beta']},
        {'heading': 'Table', 'table': {'headers': ['Item', 'Qty'], 'rows': [['Pens', '3'], ['Paper']]}},
    ],
}


def test_sanitize_text_strips_tags_and_control_chars():
    assert sanitize_text('<script>alert(1)</script>Hi\x00there', 100) == 'alert(1)Hithere'


def test_sanitize_text_enforces_length_cap():
    assert len(sanitize_text('a' * 500, 50)) == 50


def test_sanitize_document_defaults_and_shape():
    doc = sanitize_document({})
    assert doc['title'] == 'Untitled Document'
    assert doc['template'] == 'report'
    assert doc['sections'] == []


def test_sanitize_document_rejects_non_object():
    with pytest.raises(ValueError):
        sanitize_document(['not', 'a', 'dict'])


def test_sanitize_document_rejects_bad_sections_type():
    with pytest.raises(ValueError):
        sanitize_document({'sections': 'nope'})


def test_sanitize_document_pads_short_table_rows():
    doc = sanitize_document(SAMPLE)
    table = doc['sections'][1]['table']
    assert table['rows'][1] == ['Paper', '']


def test_sanitize_document_drops_empty_sections_and_non_dict_entries():
    doc = sanitize_document({'sections': [None, 'x', {'heading': '', 'body': ''}, {'heading': 'Keep'}]})
    assert [s['heading'] for s in doc['sections']] == ['Keep']


def test_sanitize_document_caps_sections():
    many = {'sections': [{'heading': f'h{i}'} for i in range(500)]}
    assert len(sanitize_document(many)['sections']) == 60


def test_plain_text_contains_headings_bullets_and_table():
    text = to_plain_text(sanitize_document(SAMPLE))
    assert 'SUMMARY' in text
    assert '  - alpha' in text
    assert 'Item | Qty' in text
    assert 'Client: Ali & Co' in text


def test_markdown_escapes_injected_markup():
    md = to_markdown(sanitize_document({'title': '<img src=x onerror=alert(1)>Title'}))
    assert '<img' not in md
    assert md.startswith('# ')


def test_markdown_renders_table_separator():
    md = to_markdown(sanitize_document(SAMPLE))
    assert '| Item | Qty |' in md
    assert '|---|---|' in md


def test_export_markdown_returns_utf8_buffer():
    buf, mime, ext = export_structured(SAMPLE, 'md')
    assert ext == 'md' and mime.startswith('text/markdown')
    assert b'# Quarterly Review' in buf.getvalue()


def test_export_pdf_and_docx_produce_bytes():
    pdf, mime, ext = export_structured(SAMPLE, 'pdf')
    assert ext == 'pdf' and mime == 'application/pdf'
    assert pdf.getvalue()[:4] == b'%PDF'

    docx, mime, ext = export_structured(SAMPLE, 'docx', language='en')
    assert ext == 'docx'
    assert docx.getvalue()[:2] == b'PK'  # zip container


def test_export_rejects_unknown_format():
    with pytest.raises(ValueError):
        export_structured(SAMPLE, 'exe')


# ---- HTTP API ----

def test_api_export_md(client):
    r = client.post('/documents/api/export/md', json={'document': SAMPLE, 'language': 'en'})
    assert r.status_code == 200
    assert r.mimetype == 'text/markdown'
    assert 'attachment' in r.headers['Content-Disposition']


def test_api_export_pdf_and_docx(client):
    for fmt in ('pdf', 'docx'):
        r = client.post(f'/documents/api/export/{fmt}', json={'document': SAMPLE})
        assert r.status_code == 200, fmt
        assert r.headers['Content-Disposition'].endswith(f'.{fmt}"') or f'.{fmt}' in r.headers['Content-Disposition']


def test_api_export_rejects_bad_format(client):
    r = client.post('/documents/api/export/exe', json={'document': SAMPLE})
    assert r.status_code == 400
    assert r.json['success'] is False


def test_api_export_rejects_non_json(client):
    r = client.post('/documents/api/export/pdf', data='plain', content_type='text/plain')
    assert r.status_code == 400
    assert 'JSON' in r.json['error']


def test_api_export_requires_document_field(client):
    r = client.post('/documents/api/export/pdf', json={'language': 'en'})
    assert r.status_code == 400


def test_api_export_neutralises_script_in_filename(client):
    r = client.post('/documents/api/export/md', json={'document': {'title': '../../etc/passwd<script>'}})
    assert r.status_code == 200
    disp = r.headers['Content-Disposition']
    assert '/' not in disp.split('filename=')[1]
    assert '<' not in disp


# ---- Integration with pages and project config ----

def test_generate_page_has_preview_button_and_modal(client):
    # The Review step (and its preview button) renders only once a draft exists.
    html = client.post('/documents/generate', data={'document_type': 'nda'}).get_data(as_text=True)
    assert 'data-open-doc-preview' in html
    assert 'id="doc-preview-modal"' in html


def test_base_page_loads_document_and_voice_scripts(client):
    html = client.get('/').get_data(as_text=True)
    for script in ('voice-core.js', 'voice-assistant.js', 'document-generator.js', 'ui.js'):
        assert script in html, script


def test_export_works_with_page_csrf_token(app):
    """The browser gets the token from the page's meta tag and sends it as a header."""
    import re
    app.config['WTF_CSRF_ENABLED'] = True
    try:
        c = app.test_client()
        # No token: the global CSRF guard must reject the POST.
        assert c.post('/documents/api/export/md', json={'document': SAMPLE}).status_code == 400
        page = c.get('/').get_data(as_text=True)
        token = re.search(r'name="csrf-token" content="([^"]+)"', page).group(1)
        r = c.post('/documents/api/export/md', json={'document': SAMPLE}, headers={'X-CSRFToken': token})
        assert r.status_code == 200
    finally:
        app.config['WTF_CSRF_ENABLED'] = False


def test_env_example_has_no_real_secrets():
    import re
    from pathlib import Path
    text = (Path(__file__).resolve().parent.parent / '.env.example').read_text()
    assert not re.search(r'gsk_[A-Za-z0-9]{10,}|AIza[0-9A-Za-z_-]{20,}', text)
    for key in ('GROQ_API_KEY=', 'GEMINI_API_KEY=', 'SECRET_KEY='):
        assert key in text


# ---- Markdown must never reach exports as raw markers ----

from app.services.structured_document import strip_markdown


def test_strip_markdown_removes_bold_and_escapes():
    assert strip_markdown('**Direct answer:** use \\_under\\_ text') == 'Direct answer: use _under_ text'


def test_strip_markdown_removes_headings_and_quotes():
    assert strip_markdown('## Title\n> quoted') == 'Title\nquoted'


def test_strip_markdown_drops_table_separator_rows():
    out = strip_markdown('| A | B |\n|---|---|\n| 1 | 2 |')
    assert '|---' not in out
    assert '1 | 2' in out


def test_sanitize_document_cleans_markdown_in_body_and_heading():
    doc = sanitize_document({'sections': [{'heading': '## **Key**', 'body': 'See **Section** 5 and \\_this\\_.'}]})
    assert doc['sections'][0]['heading'] == 'Key'
    assert doc['sections'][0]['body'] == 'See Section 5 and _this_.'


def test_pdf_export_has_no_markdown_markers():
    """Read the generated PDF text back and confirm no asterisks or escapes remain."""
    import io
    from pypdf import PdfReader
    body = '**Direct answer:** Use \\_stamp\\_ paper.\n\n- **Tell me** the type'
    buf, mime, ext = export_structured({'title': 'Talha and Ali', 'sections': [{'heading': 'Notes', 'body': body}]}, 'pdf')
    text = '\n'.join(page.extract_text() or '' for page in PdfReader(io.BytesIO(buf.getvalue())).pages)
    assert '**' not in text
    assert '\\_' not in text
    assert 'Direct answer' in text and 'stamp' in text


def test_non_breaking_hyphen_is_font_safe():
    assert '\u2011' not in sanitize_text('non\u2011judicial', 100)
    assert sanitize_text('non\u2011judicial', 100) == 'non-judicial'


def test_markdown_export_does_not_escape_plain_punctuation():
    md = to_markdown(sanitize_document({'title': 'T', 'sections': [{'heading': 'H', 'body': 'Relationship (typical). Done!'}]}))
    assert 'Relationship (typical). Done!' in md
    assert '\\(' not in md and '\\.' not in md
