from app.models import User, Document
from app.extensions import db


def test_document_creation_and_view(auth_client, app):
    """Test creating a document and viewing it."""
    response = auth_client.post('/documents/save', data={
        'title': 'Test Tenancy Agreement',
        'document_type': 'rental_agreement',
        'language': 'en',
        'content': 'This is a test tenancy agreement for Lahore premises.',
        'metadata_json': '{}'
    }, follow_redirects=True)

    assert response.status_code == 200
    with app.app_context():
        doc = Document.query.filter_by(title='Test Tenancy Agreement').first()
        assert doc is not None
        assert doc.document_type == 'rental_agreement'
        assert doc.language == 'en'

        # View route
        view_resp = auth_client.get(f'/documents/{doc.id}')
        assert view_resp.status_code == 200
        assert b'Test Tenancy Agreement' in view_resp.data


def test_document_editing(auth_client, app):
    """Test modifying an existing saved draft."""
    with app.app_context():
        user = User.query.filter_by(email='user@legalease.pk').first()
        doc = Document(user_id=user.id, title='Old Title', document_type='nda', language='en', content='Initial text', status='draft')
        db.session.add(doc)
        db.session.commit()
        doc_id = doc.id

    edit_resp = auth_client.post(f'/documents/{doc_id}/edit', data={
        'title': 'Updated NDA Title',
        'content': 'Updated NDA confidentiality clause.',
        'status': 'finalized'
    }, follow_redirects=True)

    assert edit_resp.status_code == 200
    with app.app_context():
        updated_doc = Document.query.get(doc_id)
        assert updated_doc.title == 'Updated NDA Title'
        assert updated_doc.status == 'finalized'
        assert 'Updated NDA confidentiality' in updated_doc.content


def test_document_deletion(auth_client, app):
    """Test deleting a document."""
    with app.app_context():
        user = User.query.filter_by(email='user@legalease.pk').first()
        doc = Document(user_id=user.id, title='Delete Me', document_type='affidavit', language='en', content='Content')
        db.session.add(doc)
        db.session.commit()
        doc_id = doc.id

    del_resp = auth_client.post(f'/documents/{doc_id}/delete', follow_redirects=True)
    assert del_resp.status_code == 200
    with app.app_context():
        assert Document.query.get(doc_id) is None


def test_document_downloads_pdf_and_docx(auth_client, app):
    """Test exporting saved documents as PDF and Word DOCX."""
    with app.app_context():
        user = User.query.filter_by(email='user@legalease.pk').first()
        doc = Document(user_id=user.id, title='Download Test', document_type='rental_agreement', language='en', content='Clause 1: Rental terms.')
        db.session.add(doc)
        db.session.commit()
        doc_id = doc.id

    # PDF Download
    pdf_resp = auth_client.get(f'/documents/{doc_id}/export/pdf')
    assert pdf_resp.status_code == 200
    assert pdf_resp.mimetype == 'application/pdf'
    assert len(pdf_resp.data) > 1000

    # DOCX Download
    docx_resp = auth_client.get(f'/documents/{doc_id}/export/docx')
    assert docx_resp.status_code == 200
    assert 'wordprocessingml' in docx_resp.mimetype
    assert len(docx_resp.data) > 1000


def test_document_ownership_enforcement(client, app):
    """Verify that User 2 cannot access, edit, delete, or download User 1's documents."""
    # Create User 1 and User 1's document
    with app.app_context():
        u1 = User(name='User One', email='u1@test.pk', role='user', preferred_language='en')
        u1.set_password('Pass123!')
        u2 = User(name='User Two', email='u2@test.pk', role='user', preferred_language='en')
        u2.set_password('Pass123!')
        db.session.add_all([u1, u2])
        db.session.commit()

        doc1 = Document(user_id=u1.id, title='Private Doc of User 1', document_type='nda', language='en', content='Private')
        db.session.add(doc1)
        db.session.commit()
        doc1_id = doc1.id
        u2_id = u2.id

    # Log in as User 2
    with client.session_transaction() as sess:
        sess['_user_id'] = str(u2_id)
        sess['_fresh'] = True

    # User 2 attempts to view User 1's document -> 404
    resp_view = client.get(f'/documents/{doc1_id}')
    assert resp_view.status_code == 404

    # User 2 attempts to edit User 1's document -> 404
    resp_edit = client.post(f'/documents/{doc1_id}/edit', data={'title': 'Hacked', 'content': 'Hacked'})
    assert resp_edit.status_code == 404

    # User 2 attempts to delete User 1's document -> 404
    resp_delete = client.post(f'/documents/{doc1_id}/delete')
    assert resp_delete.status_code == 404

    # User 2 attempts to download User 1's document -> 404
    resp_dl = client.get(f'/documents/{doc1_id}/export/pdf')
    assert resp_dl.status_code == 404
