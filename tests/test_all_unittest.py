"""Comprehensive Automated Test Suite for LegalEase PK.
Uses standard Python unittest framework for zero-dependency execution.
Covers Auth, Documents, Chatbot, Bilingual RTL, and Admin Authorization.
"""

import unittest
import sys
from pathlib import Path

# Set up project path
basedir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(basedir))

from app import create_app
from app.extensions import db
from app.models import User, Document, ChatConversation, ChatMessage, DocumentTemplate, LegalResource
from app.services.seeder import seed_database
from app.services.document_service import compile_document_text, generate_pdf, generate_docx


class BaseTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app('testing')
        self.app_context = self.app.app_context()
        self.app_context.push()
        self.client = self.app.test_client()

        db.create_all()
        seed_database()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def login_as_user(self):
        user = User.query.filter_by(email='user@legalease.pk').first()
        with self.client.session_transaction() as sess:
            sess['_user_id'] = str(user.id)
            sess['_fresh'] = True
        return user

    def login_as_admin(self):
        admin = User.query.filter_by(email='admin@legalease.pk').first()
        with self.client.session_transaction() as sess:
            sess['_user_id'] = str(admin.id)
            sess['_fresh'] = True
        return admin


class AuthTestCase(BaseTestCase):
    def test_registration_success(self):
        """Test standard registration of a Pakistani user."""
        response = self.client.post('/auth/register', data={
            'name': 'Hamza Ahmed',
            'email': 'hamza.ahmed@test.pk',
            'password': 'SecurePassword123!',
            'confirm_password': 'SecurePassword123!',
            'preferred_language': 'en',
            'terms_accepted': 'y'
        }, follow_redirects=True)

        self.assertEqual(response.status_code, 200)
        user = User.query.filter_by(email='hamza.ahmed@test.pk').first()
        self.assertIsNotNone(user)
        self.assertEqual(user.name, 'Hamza Ahmed')
        self.assertEqual(user.role, 'user')
        self.assertTrue(user.check_password('SecurePassword123!'))

    def test_duplicate_registration_prevention(self):
        """Test rejection of duplicate email registration."""
        self.client.post('/auth/register', data={
            'name': 'First User',
            'email': 'duplicate@test.pk',
            'password': 'Password123!',
            'confirm_password': 'Password123!',
            'preferred_language': 'en',
            'terms_accepted': 'y'
        }, follow_redirects=True)

        # Log out first so we can test submitting registration again as guest
        self.client.get('/auth/logout', follow_redirects=True)

        response = self.client.post('/auth/register', data={
            'name': 'Duplicate User',
            'email': 'duplicate@test.pk',
            'password': 'Password123!',
            'confirm_password': 'Password123!',
            'preferred_language': 'en',
            'terms_accepted': 'y'
        }, follow_redirects=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'already exists', response.data)

    def test_login_and_logout(self):
        """Test login and logout flow."""
        login_resp = self.client.post('/auth/login', data={
            'email': 'user@legalease.pk',
            'password': 'UserPassword123!'
        }, follow_redirects=True)
        self.assertEqual(login_resp.status_code, 200)
        self.assertIn(b'Welcome back', login_resp.data)

        logout_resp = self.client.get('/auth/logout', follow_redirects=True)
        self.assertEqual(logout_resp.status_code, 200)
        self.assertIn(b'signed out safely', logout_resp.data)

    def test_invalid_login(self):
        """Test invalid credentials rejected."""
        resp = self.client.post('/auth/login', data={
            'email': 'user@legalease.pk',
            'password': 'WrongPassword999'
        }, follow_redirects=True)
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'Invalid email or password', resp.data)

    def test_unauthorized_access(self):
        """Test unauthenticated users redirected to login."""
        resp = self.client.get('/dashboard/', follow_redirects=False)
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/auth/login', resp.location)


class DocumentsTestCase(BaseTestCase):
    def test_document_creation_and_view(self):
        """Test creating and viewing a legal document draft."""
        self.login_as_user()
        resp = self.client.post('/documents/save', data={
            'title': 'Lahore Tenancy Agreement',
            'document_type': 'rental_agreement',
            'language': 'en',
            'content': 'Standard Tenancy Agreement Clauses for Punjab property.',
            'metadata_json': '{}'
        }, follow_redirects=True)

        self.assertEqual(resp.status_code, 200)
        doc = Document.query.filter_by(title='Lahore Tenancy Agreement').first()
        self.assertIsNotNone(doc)
        self.assertEqual(doc.document_type, 'rental_agreement')

        view_resp = self.client.get(f'/documents/{doc.id}')
        self.assertEqual(view_resp.status_code, 200)
        self.assertIn(b'Lahore Tenancy Agreement', view_resp.data)

    def test_document_edit_and_delete(self):
        """Test editing and deleting a draft."""
        user = self.login_as_user()
        doc = Document(user_id=user.id, title='Old NDA Title', document_type='nda', language='en', content='Initial draft', status='draft')
        db.session.add(doc)
        db.session.commit()
        doc_id = doc.id

        # Edit
        edit_resp = self.client.post(f'/documents/{doc_id}/edit', data={
            'title': 'Finalized NDA Karachi',
            'content': 'Updated confidentiality provisions.',
            'status': 'finalized'
        }, follow_redirects=True)
        self.assertEqual(edit_resp.status_code, 200)

        updated = db.session.get(Document, doc_id)
        self.assertEqual(updated.title, 'Finalized NDA Karachi')
        self.assertEqual(updated.status, 'finalized')

        # Delete
        del_resp = self.client.post(f'/documents/{doc_id}/delete', follow_redirects=True)
        self.assertEqual(del_resp.status_code, 200)
        self.assertIsNone(db.session.get(Document, doc_id))

    def test_document_download_exports(self):
        """Test generating and downloading PDF and DOCX files."""
        user = self.login_as_user()
        doc = Document(user_id=user.id, title='Export Test Doc', document_type='rental_agreement', language='en', content='Terms and conditions.')
        db.session.add(doc)
        db.session.commit()

        # PDF Export
        pdf_resp = self.client.get(f'/documents/{doc.id}/export/pdf')
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertEqual(pdf_resp.mimetype, 'application/pdf')
        self.assertGreater(len(pdf_resp.data), 1000)

        # DOCX Export
        docx_resp = self.client.get(f'/documents/{doc.id}/export/docx')
        self.assertEqual(docx_resp.status_code, 200)
        self.assertIn('wordprocessingml', docx_resp.mimetype)
        self.assertGreater(len(docx_resp.data), 1000)

    def test_document_ownership_security(self):
        """Strictly enforce that User 2 cannot access, edit, delete, or download User 1's documents."""
        # Create User 1 and User 1's document
        u1 = User(name='User 1', email='u1@test.pk', role='user')
        u1.set_password('Pass123!')
        u2 = User(name='User 2', email='u2@test.pk', role='user')
        u2.set_password('Pass123!')
        db.session.add_all([u1, u2])
        db.session.commit()

        doc1 = Document(user_id=u1.id, title='Confidential Contract User 1', document_type='nda', language='en', content='Secret')
        db.session.add(doc1)
        db.session.commit()
        doc1_id = doc1.id

        # Log in as User 2
        with self.client.session_transaction() as sess:
            sess['_user_id'] = str(u2.id)
            sess['_fresh'] = True

        # Attempt read -> 404
        self.assertEqual(self.client.get(f'/documents/{doc1_id}').status_code, 404)
        # Attempt edit -> 404
        self.assertEqual(self.client.post(f'/documents/{doc1_id}/edit', data={'title': 'Malicious'}).status_code, 404)
        # Attempt delete -> 404
        self.assertEqual(self.client.post(f'/documents/{doc1_id}/delete').status_code, 404)
        # Attempt download -> 404
        self.assertEqual(self.client.get(f'/documents/{doc1_id}/export/pdf').status_code, 404)


class ChatbotTestCase(BaseTestCase):
    def test_message_validation(self):
        """Test chat input validation."""
        resp = self.client.post('/chatbot/message', json={'message': ''})
        self.assertEqual(resp.status_code, 400)
        self.assertIn('cannot be empty', resp.json.get('error', ''))

    def test_chatbot_knowledge_reply(self):
        """Test that chatbot returns structured Pakistani legal knowledge without error."""
        resp = self.client.post('/chatbot/message', json={
            'message': 'Can rent be increased during an 11-month lease agreement in Punjab?',
            'language': 'en'
        })
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.json.get('success'))
        self.assertIn('reply', resp.json)
        self.assertGreater(len(resp.json['reply']), 30)

    def test_conversation_isolation(self):
        """Verify conversational threads are isolated by user."""
        u1 = User(name='Client 1', email='client1@test.pk', role='user')
        u1.set_password('Pass123!')
        u2 = User(name='Client 2', email='client2@test.pk', role='user')
        u2.set_password('Pass123!')
        db.session.add_all([u1, u2])
        db.session.commit()

        conv1 = ChatConversation(user_id=u1.id, title='Client 1 Dispute Chat')
        db.session.add(conv1)
        db.session.commit()
        conv1_id = conv1.id

        # Log in as Client 2
        with self.client.session_transaction() as sess:
            sess['_user_id'] = str(u2.id)
            sess['_fresh'] = True

        # Client 2 attempts to delete Client 1's conversation -> 404
        del_resp = self.client.post(f'/chatbot/delete/{conv1_id}')
        self.assertEqual(del_resp.status_code, 404)


class LanguageTestCase(BaseTestCase):
    def test_language_switch_and_rtl(self):
        """Test Urdu selection sets RTL layout direction and translations."""
        resp = self.client.get('/set-language/ur', follow_redirects=True)
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'dir="rtl"', resp.data)
        self.assertIn(b'lang="ur"', resp.data)

        # English switch
        resp_en = self.client.get('/set-language/en', follow_redirects=True)
        self.assertEqual(resp_en.status_code, 200)
        self.assertIn(b'dir="ltr"', resp_en.data)
        self.assertIn(b'lang="en"', resp_en.data)

    def test_urdu_document_compilation_and_export(self):
        """Test compiling Urdu document and rendering Urdu PDF/DOCX."""
        data_ur = {
            'landlord_name': 'عمران خان',
            'landlord_cnic': '35201-9876543-1',
            'tenant_name': 'بلال احمد',
            'tenant_cnic': '35201-1234567-9',
            'monthly_rent': '75000',
            'duration_months': '11'
        }
        urdu_text = compile_document_text('rental_agreement', data_ur, language='ur')
        self.assertIn('معاہدہ کرایہ داری', urdu_text)
        self.assertIn('عمران خان', urdu_text)

        # PDF export with reshaping
        pdf_buf = generate_pdf('کرایہ نامہ', urdu_text, language='ur')
        self.assertGreater(len(pdf_buf.getvalue()), 1000)

        # Word export
        docx_buf = generate_docx('کرایہ نامہ', urdu_text, language='ur')
        self.assertGreater(len(docx_buf.getvalue()), 1000)


class AdminTestCase(BaseTestCase):
    def test_admin_access_allowed(self):
        """Test administrator access to control panel."""
        self.login_as_admin()
        resp = self.client.get('/admin/')
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'Administration', resp.data)

    def test_normal_user_blocked(self):
        """Test non-admin user blocked with 403 Forbidden."""
        self.login_as_user()
        resp = self.client.get('/admin/')
        self.assertEqual(resp.status_code, 403)

    def test_unauthenticated_blocked(self):
        """Test anonymous visitor redirected to login."""
        resp = self.client.get('/admin/', follow_redirects=False)
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/auth/login', resp.location)

    def test_admin_role_toggle(self):
        """Test admin promoting a user to admin."""
        self.login_as_admin()
        user = User.query.filter_by(email='user@legalease.pk').first()
        self.assertEqual(user.role, 'user')

        toggle_resp = self.client.post(f'/admin/users/{user.id}/toggle-role', follow_redirects=True)
        self.assertEqual(toggle_resp.status_code, 200)

        updated_user = db.session.get(User, user.id)
        self.assertEqual(updated_user.role, 'admin')


if __name__ == '__main__':
    unittest.main(verbosity=2)
