from app.models import User, DocumentTemplate, LegalResource
from app.extensions import db


def test_admin_access_allowed(admin_client):
    """Test administrator has access to admin dashboard and subpages."""
    resp = admin_client.get('/admin/')
    assert resp.status_code == 200
    assert b'Administrator Dashboard' in resp.data or b'Administration' in resp.data

    users_resp = admin_client.get('/admin/users')
    assert users_resp.status_code == 200

    templates_resp = admin_client.get('/admin/templates')
    assert templates_resp.status_code == 200


def test_normal_user_blocked_from_admin(auth_client):
    """Verify standard users receive 403 Forbidden on admin routes."""
    resp = auth_client.get('/admin/')
    assert resp.status_code == 403

    users_resp = auth_client.get('/admin/users')
    assert users_resp.status_code == 403


def test_unauthenticated_user_redirected_from_admin(client):
    """Verify anonymous visitors are redirected to login."""
    resp = client.get('/admin/', follow_redirects=False)
    assert resp.status_code == 302
    assert '/auth/login' in resp.location


def test_admin_role_toggle(admin_client, app):
    """Test admin toggling another user's role."""
    with app.app_context():
        target = User(name='Target User', email='target@test.pk', role='user')
        target.set_password('Pass123!')
        db.session.add(target)
        db.session.commit()
        target_id = target.id

    toggle_resp = admin_client.post(f'/admin/users/{target_id}/toggle-role', follow_redirects=True)
    assert toggle_resp.status_code == 200
    with app.app_context():
        updated_target = User.query.get(target_id)
        assert updated_target.role == 'admin'
