"""Python-side checks for the voice assistant backend contract.

The browser logic is covered by tests/js/*.test.js (node:test). These tests
confirm the endpoint the adapter calls behaves as the adapter expects.
"""
from app.models import User
from app.extensions import db


def test_voice_endpoint_rejects_empty_message(client):
    r = client.post('/chatbot/message', json={'message': '   '})
    assert r.status_code == 400
    assert 'error' in r.json


def test_voice_endpoint_rejects_oversize_message(client):
    r = client.post('/chatbot/message', json={'message': 'a' * 4001})
    assert r.status_code == 400


def test_voice_endpoint_returns_reply_shape(client):
    r = client.post('/chatbot/message', json={'message': 'What is a stamp duty?', 'language': 'en'})
    assert r.status_code == 200
    body = r.json
    assert body['success'] is True
    assert isinstance(body['reply'], str) and body['reply']
    # Adapter relies on these keys being present or absent-but-safe.
    assert 'conversation_id' in body


def test_voice_panel_embedded_with_csrf_and_endpoint(client):
    html = client.get('/').get_data(as_text=True)
    assert 'id="va-panel"' in html
    assert 'data-endpoint="/chatbot/message"' in html
    assert 'data-csrf=' in html


def test_voice_assets_are_served(client):
    for path in ('/static/js/voice-core.js', '/static/js/voice-assistant.js', '/static/js/ui.js', '/static/js/document-generator.js'):
        assert client.get(path).status_code == 200, path
