import pytest
import sys
from pathlib import Path

# Add project root to path
basedir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(basedir))

from app import create_app
from app.extensions import db
from app.models import User, Document, DocumentTemplate, LegalResource
from app.services.seeder import seed_database


@pytest.fixture
def app():
    app = create_app('testing')
    with app.app_context():
        db.create_all()
        seed_database()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def runner(app):
    return app.test_cli_runner()


@pytest.fixture
def auth_client(client, app):
    """Client logged in as a normal user."""
    with app.app_context():
        user = User.query.filter_by(email='user@legalease.pk').first()
        if not user:
            user = User(name='Test User', email='user@legalease.pk', role='user', preferred_language='en')
            user.set_password('UserPassword123!')
            db.session.add(user)
            db.session.commit()

    with client.session_transaction() as sess:
        sess['_user_id'] = str(user.id)
        sess['_fresh'] = True
    return client


@pytest.fixture
def admin_client(client, app):
    """Client logged in as an administrator."""
    with app.app_context():
        admin = User.query.filter_by(email='admin@legalease.pk').first()
        if not admin:
            admin = User(name='Admin', email='admin@legalease.pk', role='admin', preferred_language='en')
            admin.set_password('AdminPassword123!')
            db.session.add(admin)
            db.session.commit()

    with client.session_transaction() as sess:
        sess['_user_id'] = str(admin.id)
        sess['_fresh'] = True
    return client
