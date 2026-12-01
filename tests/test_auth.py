from app.models import User


def test_registration_success(client, app):
    """Test standard user registration."""
    response = client.post('/auth/register', data={
        'name': 'Hamza Ahmed',
        'email': 'hamza@test.pk',
        'password': 'SecurePassword123!',
        'confirm_password': 'SecurePassword123!',
        'preferred_language': 'en',
        'terms_accepted': 'y'
    }, follow_redirects=True)

    assert response.status_code == 200
    with app.app_context():
        user = User.query.filter_by(email='hamza@test.pk').first()
        assert user is not None
        assert user.name == 'Hamza Ahmed'
        assert user.role == 'user'
        assert user.check_password('SecurePassword123!') is True


def test_duplicate_registration_rejected(client, app):
    """Test prevention of duplicate email registration."""
    # First registration
    client.post('/auth/register', data={
        'name': 'First User',
        'email': 'duplicate@test.pk',
        'password': 'Password123!',
        'confirm_password': 'Password123!',
        'preferred_language': 'en',
        'terms_accepted': 'y'
    }, follow_redirects=True)

    # Log out first so we can test submitting registration again as guest
    client.get('/auth/logout', follow_redirects=True)

    # Attempt second registration with same email
    response = client.post('/auth/register', data={
        'name': 'Second User',
        'email': 'duplicate@test.pk',
        'password': 'DifferentPassword123!',
        'confirm_password': 'DifferentPassword123!',
        'preferred_language': 'en',
        'terms_accepted': 'y'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b'already exists' in response.data


def test_login_and_logout(client, app):
    """Test login and logout workflow."""
    # Valid login
    response = client.post('/auth/login', data={
        'email': 'user@legalease.pk',
        'password': 'UserPassword123!'
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b'Welcome back' in response.data

    # Logout
    logout_resp = client.get('/auth/logout', follow_redirects=True)
    assert logout_resp.status_code == 200
    assert b'signed out safely' in logout_resp.data


def test_invalid_login(client):
    """Test login failure on incorrect password."""
    response = client.post('/auth/login', data={
        'email': 'user@legalease.pk',
        'password': 'WrongPassword999'
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b'Invalid email or password' in response.data


def test_unauthorized_access_redirect(client):
    """Test protected routes redirect unauthenticated users to login."""
    response = client.get('/dashboard/', follow_redirects=False)
    assert response.status_code == 302
    assert '/auth/login' in response.location
