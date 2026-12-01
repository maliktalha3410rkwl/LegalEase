from app.services.document_service import compile_document_text, generate_pdf, generate_docx


def test_language_switching(client):
    """Test switching between English and Urdu."""
    # Switch to Urdu
    resp_ur = client.get('/set-language/ur', follow_redirects=True)
    assert resp_ur.status_code == 200
    assert b'dir="rtl"' in resp_ur.data
    assert b'lang="ur"' in resp_ur.data

    # Switch back to English
    resp_en = client.get('/set-language/en', follow_redirects=True)
    assert resp_en.status_code == 200
    assert b'dir="ltr"' in resp_en.data
    assert b'lang="en"' in resp_en.data


def test_urdu_rtl_layout_rendered(client):
    """Verify Urdu interface renders with proper RTL layout direction and translations."""
    with client.session_transaction() as sess:
        sess['lang'] = 'ur'

    response = client.get('/')
    assert response.status_code == 200
    assert b'dir="rtl"' in response.data
    # Check Urdu translation is present
    assert 'لیگل ایز پاکستان'.encode('utf-8') in response.data


def test_independent_document_language():
    """Verify that document language is independent of interface language."""
    # Draft Rental Agreement in Urdu
    data_ur = {'landlord_name': 'احمد', 'tenant_name': 'عمر', 'monthly_rent': '50000'}
    text_ur = compile_document_text('rental_agreement', data_ur, language='ur')
    assert 'کرایہ نامہ' in text_ur

    # Test PDF and DOCX generation in Urdu
    pdf_buf = generate_pdf('کرایہ نامہ', text_ur, language='ur')
    assert len(pdf_buf.getvalue()) > 500

    docx_buf = generate_docx('کرایہ نامہ', text_ur, language='ur')
    assert len(docx_buf.getvalue()) > 500
