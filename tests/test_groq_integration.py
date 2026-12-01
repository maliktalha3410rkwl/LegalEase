"""Tests for Groq AI integration, bilingual legal queries, transparency, and fallback behavior."""

import os
import sys
import unittest
from pathlib import Path

# Load project environment
basedir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(basedir))
from dotenv import load_dotenv
load_dotenv(basedir / '.env')

from app import create_app
from app.extensions import db
from app.services.ai_service import AIService, ai_service
from app.services.seeder import seed_database
from app.models import User, ChatConversation, ChatMessage


class GroqIntegrationTestCase(unittest.TestCase):
    def setUp(self):
        # Create development/live-configured test app to test real Groq key
        self.app = create_app('development')
        self.app.config['WTF_CSRF_ENABLED'] = False
        self.app_context = self.app.app_context()
        self.app_context.push()
        self.client = self.app.test_client()

    def tearDown(self):
        self.app_context.pop()

    def test_01_groq_key_loading(self):
        """Confirm that the application loads GROQ_API_KEY from .env without printing secrets."""
        key = self.app.config.get('GROQ_API_KEY')
        self.assertTrue(key, "GROQ_API_KEY should be present in app.config")
        self.assertTrue(isinstance(key, str))
        self.assertTrue(len(key) > 20, "GROQ_API_KEY should be a non-trivial key string")
        self.assertTrue(key.startswith('gsk_'), "Standard Groq API key should start with 'gsk_'")
        
        # Verify model
        model = self.app.config.get('GROQ_MODEL')
        self.assertTrue(model, "GROQ_MODEL should be configured")
        self.assertEqual(model, "openai/gpt-oss-120b")

        # Verify ai_service property resolution
        self.assertEqual(ai_service.groq_api_key, key)
        self.assertEqual(ai_service.groq_model, model)
        self.assertEqual(ai_service.active_provider, 'groq')
        self.assertTrue(ai_service.is_configured)
        self.assertEqual(ai_service.provider_name, 'Groq AI')

    def test_02_groq_live_request_english(self):
        """Make an actual test request to Groq in English and verify the response."""
        question = "What is the notice period required to terminate a tenancy under the Punjab Rented Premises Act 2009?"
        result = ai_service.ask_assistant(
            question=question,
            category="tenancy",
            jurisdiction="Punjab",
            language="en"
        )

        self.assertTrue(result.get("success"), f"Groq request failed: {result.get('error')}")
        self.assertTrue(result.get("is_live_ai"))
        self.assertIn("Groq AI", result.get("provider", ""))
        self.assertEqual(result.get("model"), "openai/gpt-oss-120b")

        answer = result.get("answer", "")
        self.assertTrue(len(answer) > 100, "Answer should be substantive")

        # Confirm old Gemini warning no longer appears
        self.assertNotIn("Gemini live API key is not currently set or active", answer)
        self.assertNotIn("verified Pakistani statutory knowledge mode", answer)
        self.assertNotIn("GEMINI_API_KEY", answer)

    def test_03_groq_live_request_urdu(self):
        """Make an actual test request to Groq in Urdu and verify the response."""
        question = "کیا پاکستان میں کرایہ داری کا معاہدہ تحریری اور رجسٹرڈ ہونا ضروری ہے؟"
        result = ai_service.ask_assistant(
            question=question,
            category="tenancy",
            jurisdiction="Punjab",
            language="ur"
        )

        self.assertTrue(result.get("success"), f"Groq Urdu request failed: {result.get('error')}")
        self.assertTrue(result.get("is_live_ai"))
        self.assertIn("Groq AI", result.get("provider", ""))

        answer = result.get("answer", "")
        self.assertTrue(len(answer) > 50, "Urdu answer should be substantive")

        # Confirm old Gemini notice does not appear
        self.assertNotIn("GEMINI_API_KEY", answer)
        self.assertNotIn("Gemini live API key", answer)

    def test_04_chatbot_groq_live_turn(self):
        """Confirm chatbot multi-turn conversation returns real responses from Groq."""
        history = [
            {"role": "user", "content": "What is an NDA under Pakistani contract law?"}
        ]
        resp = ai_service.generate_chat_reply(history, language="en")
        self.assertTrue(resp.get("success"))
        self.assertTrue(resp.get("is_live_ai"))
        self.assertIn("Groq AI", resp.get("provider", ""))
        self.assertTrue(len(resp.get("reply", "")) > 50)
        self.assertNotIn("Gemini", resp.get("reply", ""))

    def test_05_missing_key_behavior(self):
        """Confirm missing-key case shows clear configuration notice without misleading verified claim."""
        offline_service = AIService(groq_api_key='', gemini_api_key='')
        self.assertFalse(offline_service.is_configured)
        self.assertEqual(offline_service.active_provider, 'offline')

        # Assistant in English
        result = offline_service.ask_assistant("Can rent be increased anytime in Karachi?")
        self.assertTrue(result.get("success"))
        self.assertFalse(result.get("is_live_ai"))
        self.assertIn("Local Knowledge Base (Reference Only)", result.get("provider"))
        self.assertIn("GROQ_API_KEY", result.get("configuration_notice", ""))
        self.assertNotIn("Gemini live API key is not currently set or active", result["answer"])
        self.assertNotIn("verified Pakistani statutory knowledge mode", result["answer"])
        self.assertIn("Local Statutory Reference", result["answer"])

        # Chatbot in English
        chat_resp = offline_service.generate_chat_reply([{"role": "user", "content": "How to register a firm?"}])
        self.assertTrue(chat_resp.get("success"))
        self.assertFalse(chat_resp.get("is_live_ai"))
        self.assertIn("GROQ_API_KEY", chat_resp.get("configuration_notice", ""))

    def test_06_groq_api_error_handling(self):
        """Confirm API error cases return friendly error and do not silently substitute unverified templates as live."""
        broken_service = AIService(groq_api_key='gsk_invalid_test_key_definitely_fails_1234567890')
        result = broken_service.ask_assistant("Can an employer terminate employment without notice?")
        self.assertFalse(result.get("success"))
        self.assertIn("error", result)
        self.assertIn("Groq AI", result.get("provider"))
        self.assertTrue(result.get("is_live_ai"))

        chat_resp = broken_service.generate_chat_reply([{"role": "user", "content": "Hello"}])
        self.assertFalse(chat_resp.get("success"))
        self.assertIn("error", chat_resp)

    def test_07_http_route_integration_assistant(self):
        """Test HTTP POST /assistant/ returns Groq response and no Gemini warning in HTML."""
        response = self.client.post('/assistant/', data={
            'question': 'What are the main requirements for a valid commercial contract under Contract Act 1872?',
            'category': 'contracts',
            'jurisdiction': 'Pakistan Federal',
            'language': 'en'
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Groq AI', response.data)
        self.assertIn(b'Live AI Response', response.data)
        self.assertNotIn(b'Gemini live API key is not currently set or active', response.data)
        self.assertNotIn(b'verified Pakistani statutory knowledge mode', response.data)

    def test_08_http_route_integration_chatbot(self):
        """Test HTTP POST /chatbot/message returns Groq provider in JSON response."""
        response = self.client.post('/chatbot/message', json={
            'message': 'Briefly explain the Stamp Act 1899 requirements in Pakistan.',
            'language': 'en'
        })
        self.assertEqual(response.status_code, 200)
        data = response.json
        self.assertTrue(data.get('success'))
        self.assertIn('Groq AI', data.get('provider', ''))
        self.assertTrue(len(data.get('reply', '')) > 30)


if __name__ == '__main__':
    unittest.main()
