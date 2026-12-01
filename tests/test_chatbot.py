from app.models import User, ChatConversation, ChatMessage
from app.extensions import db


def test_chat_message_validation(client):
    """Test empty message validation."""
    response = client.post('/chatbot/message', json={
        'message': ''
    })
    assert response.status_code == 400
    assert 'cannot be empty' in response.json['error']


def test_chat_message_offline_fallback(client):
    """Test that chatbot returns structured Pakistani legal principles even when API key is missing."""
    response = client.post('/chatbot/message', json={
        'message': 'What are the rules for eviction of a tenant in Lahore?',
        'language': 'en'
    })
    assert response.status_code == 200
    data = response.json
    assert data['success'] is True
    assert 'reply' in data
    assert len(data['reply']) > 50


def test_conversation_ownership_isolation(client, app):
    """Test that users cannot delete each other's conversations."""
    with app.app_context():
        u1 = User(name='User 1', email='chat_u1@test.pk', role='user')
        u1.set_password('Pass123!')
        u2 = User(name='User 2', email='chat_u2@test.pk', role='user')
        u2.set_password('Pass123!')
        db.session.add_all([u1, u2])
        db.session.commit()

        conv1 = ChatConversation(user_id=u1.id, title="User 1 Confidential Chat")
        db.session.add(conv1)
        db.session.commit()
        conv1_id = conv1.id
        u2_id = u2.id

    # Log in as User 2
    with client.session_transaction() as sess:
        sess['_user_id'] = str(u2_id)
        sess['_fresh'] = True

    # User 2 tries to delete User 1's conversation -> 404
    del_resp = client.post(f'/chatbot/delete/{conv1_id}')
    assert del_resp.status_code == 404


def test_assistant_query_execution(client):
    """Test AI Legal Assistant page post request."""
    response = client.post('/assistant/', data={
        'question': 'Can an employer terminate employment without notice in Karachi?',
        'category': 'employment',
        'jurisdiction': 'Sindh',
        'language': 'en'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b'Summary of Pakistani Legal Framework' in response.data or b'Legal Analysis' in response.data
