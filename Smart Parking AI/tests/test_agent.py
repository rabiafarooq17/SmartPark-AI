"""
SmartPark AI - AI Agent Core Unit Tests
=============================================================================
Validates natural-language dialogue handling, multi-turn state memory,
tool selection, LLM provider switching, and confirmation safety protocols.
=============================================================================
"""

import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from agent.activity_logger import get_recent_activity_logs, sanitize_data
from agent.core import SmartParkAgent
from agent.llm_provider import GeminiProvider, OfflineLLMProvider, get_llm_provider
from agent.tools import cancel_reservation
from database.init_db import initialize_database


class TestAgentCorePhase4(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # Guarantee fresh database state before test suite runs
        initialize_database(force=True)

    def setUp(self):
        # Fresh agent instance in offline mode for reproducible unit tests
        self.agent = SmartParkAgent(provider="offline", user_id=1)

    def test_01_agent_initialization(self):
        """Verify agent initializes with correct provider and empty state."""
        self.assertIsInstance(self.agent.provider_engine, OfflineLLMProvider)
        self.assertEqual(len(self.agent.conversation_history), 0)
        self.assertIsNone(self.agent.pending_action)

    def test_02_cheapest_parking_intent(self):
        """Test user asking for cheapest parking space."""
        reply = self.agent.chat("Find me the cheapest available parking space")
        self.assertIn("recommend_parking_slot", reply["tools_called"])
        self.assertIn("Slot C-", reply["response"])
        self.assertEqual(reply["agent_mode"], "offline_fallback")

    def test_03_closest_entrance_intent(self):
        """Test user asking for parking near the entrance."""
        reply = self.agent.chat("Find a space near the entrance for 2 hours")
        self.assertIn("recommend_parking_slot", reply["tools_called"])
        self.assertIn("Slot A-", reply["response"])
        self.assertIn("entrance", reply["response"].lower())

    def test_04_budget_constrained_request(self):
        """Test user specifying a budget limit."""
        reply = self.agent.chat("I need parking for 2 hours under Rs. 80")
        self.assertIn("recommend_parking_slot", reply["tools_called"])
        self.assertIn("Slot C-", reply["response"])

    def test_05_predict_crowd_intent(self):
        """Test user asking for traffic or crowd forecast."""
        reply = self.agent.chat("Is Area A crowded at 9 AM?")
        self.assertIn("predict_parking_availability", reply["tools_called"])
        self.assertIn("Area A", reply["response"])
        self.assertIn("occupied", reply["response"].lower())

    def test_06_calculate_fee_intent(self):
        """Test user asking for fee calculation."""
        reply = self.agent.chat("Calculate fee for Area B for 3 hours")
        self.assertIn("calculate_parking_fee", reply["tools_called"])
        self.assertIn("Rs.", reply["response"])

    def test_07_view_reservations_intent(self):
        """Test user requesting booking history."""
        reply = self.agent.chat("Show my reservations")
        self.assertIn("get_user_reservations", reply["tools_called"])
        self.assertTrue("reservation" in reply["response"].lower() or "no active" in reply["response"].lower())

    def test_08_multi_turn_booking_confirmation_guardrail(self):
        """
        Critical Academic Check:
        Turn 1: User says 'Book slot B-08' -> MUST pause and ask confirmation.
        Turn 2: User says 'Yes' -> MUST complete booking.
        """
        # Turn 1: Initial booking request
        turn1 = self.agent.chat("Please book slot B-08 for 2 hours")
        self.assertEqual(turn1["booking_status"], "pending_confirmation")
        self.assertIsNotNone(self.agent.pending_action)
        self.assertIn("Please confirm", turn1["response"])

        # Turn 2: User confirms
        turn2 = self.agent.chat("Yes, please confirm")
        self.assertEqual(turn2["booking_status"], "confirmed")
        self.assertIn("Booking Confirmed!", turn2["response"])
        self.assertIn("RES-", turn2["response"])
        self.assertIsNone(self.agent.pending_action)

        # Cleanup booking
        res_code = turn2["tool_results"]["reservation_code"]
        cancel_reservation(res_code, confirmed=True)

    def test_09_multi_turn_cancellation_confirmation_guardrail(self):
        """
        Critical Academic Check:
        Turn 1: User asks to cancel -> MUST ask confirmation.
        Turn 2: User says 'No' -> MUST abort without cancelling.
        """
        # Create a confirmed booking first
        self.agent.chat("Book slot C-08 for 1 hour")
        confirm_reply = self.agent.chat("Yes, confirm")
        res_code = confirm_reply["tool_results"]["reservation_code"]

        # Turn 1: Cancellation request
        turn1 = self.agent.chat(f"Cancel reservation {res_code}")
        self.assertEqual(turn1["booking_status"], "pending_confirmation")
        self.assertIn("confirm cancellation", turn1["response"].lower())

        # Turn 2: User aborts
        turn2 = self.agent.chat("No, do not cancel")
        self.assertEqual(turn2["booking_status"], "rejected")
        self.assertIn("cancelled and no changes were made", turn2["response"])
        self.assertIsNone(self.agent.pending_action)

        # Cleanup booking
        cancel_reservation(res_code, confirmed=True)

    def test_10_activity_logging_and_sanitization(self):
        """Verify logged turns are recorded without sensitive tokens."""
        logs = get_recent_activity_logs(limit=5)
        self.assertGreater(len(logs), 0)

        # Test sanitizer
        dirty_data = {"user": "ali", "api_key": "AIzaSySecret123", "password": "pass"}
        cleaned = sanitize_data(dirty_data)
        self.assertEqual(cleaned["api_key"], "[REDACTED]")
        self.assertEqual(cleaned["password"], "[REDACTED]")

    def test_11_llm_provider_offline_fallback_on_missing_key(self):
        """Verify provider falls back to offline cleanly when no key is set."""
        provider = get_llm_provider(force_provider="gemini")
        # Since no GEMINI_API_KEY is configured in test, it must return OfflineLLMProvider
        self.assertIsInstance(provider, OfflineLLMProvider)
        self.assertFalse(provider.is_online)

    @patch("requests.post")
    def test_12_mocked_online_llm_tool_execution(self, mock_post):
        """Verify agent handles an online LLM tool call response."""
        # Mock Gemini API returning a function call to search_available_slots
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "candidates": [{
                "content": {
                    "parts": [{
                        "functionCall": {
                            "name": "search_available_slots",
                            "args": {"needs_ev": True}
                        }
                    }]
                }
            }]
        }
        mock_post.return_value = mock_response

        # Instantiate Gemini provider with mock key
        gemini_agent = SmartParkAgent(provider="gemini")
        gemini_agent.provider_engine = GeminiProvider(api_key="mock_test_key_12345")

        reply = gemini_agent.chat("Find electric vehicle spaces")
        self.assertIn("search_available_slots", reply["tools_called"])


if __name__ == "__main__":
    unittest.main()
