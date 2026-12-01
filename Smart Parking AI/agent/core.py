"""
SmartPark AI - Central Agent Brain & Orchestrator
=============================================================================
Orchestrates natural language processing, tool selection, confirmation safety,
and multi-turn conversation memory.

DUAL-ENGINE ARCHITECTURE:
1. Online LLM Mode: Configurable Gemini / OpenAI API with function calling.
2. Offline Fallback Mode: 100% local rule-based intent parsing (Zero API cost).
=============================================================================
"""

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from agent.activity_logger import log_agent_turn
from agent.llm_provider import BaseLLMProvider, get_llm_provider
from agent.local_fallback import LocalFallbackAgent
from agent.tools import (
    AGENT_TOOLS_METADATA,
    execute_tool
)

SYSTEM_PROMPT = """
You are SmartPark AI, an intelligent university-level parking management assistant.
Your goal is to help drivers find, compare, and reserve parking spaces safely and efficiently.

GUIDELINES:
1. Always be polite, concise, and helpful.
2. When users ask for parking, use the `recommend_parking_slot` tool to compute scores.
3. CRITICAL SAFETY RULE: You must NEVER finalize a reservation or cancellation without explicit confirmation.
   - For booking: Call `create_reservation` with `confirmed=False`. It will return a price quote and confirmation prompt.
   - Only call with `confirmed=True` after the user explicitly says 'Yes', 'Confirm', or 'Proceed'.
4. Explain WHY a slot is recommended based on price, walking distance, and predicted crowd levels.
"""


class SmartParkAgent:
    """
    Main Intelligent Parking Assistant Orchestrator.
    """

    def __init__(self, provider: Optional[str] = None, user_id: int = 1):
        self.user_id = user_id
        self.provider_engine = get_llm_provider(force_provider=provider)
        self.fallback_engine = LocalFallbackAgent()
        self.conversation_history: List[Dict[str, str]] = []
        self.pending_action: Optional[Dict[str, Any]] = None

    def reset_conversation(self):
        """Clears memory and pending confirmation states."""
        self.conversation_history = []
        self.pending_action = None

    @property
    def provider_type(self) -> str:
        return getattr(self.provider_engine, "name", "offline")

    @property
    def provider(self):
        return self.provider_engine

    @property
    def pending_confirmation(self) -> Optional[Dict[str, Any]]:
        return self.pending_action

    @pending_confirmation.setter
    def pending_confirmation(self, val):
        self.pending_action = val

    def run(self, user_prompt: str, user_id: Optional[int] = None) -> Dict[str, Any]:
        """Alias for chat() with enriched UI-ready metadata."""
        if user_id is not None:
            self.user_id = user_id
        res = self.chat(user_prompt)
        res["tools_used"] = [{"tool_name": t, "result": res["tool_results"]} for t in res.get("tools_called", [])]
        res["requires_confirmation"] = bool(self.pending_action)
        return res

    def chat(self, user_prompt: str) -> Dict[str, Any]:
        """
        Processes a single turn of user input.
        """
        user_prompt = str(user_prompt).strip()
        if not user_prompt:
            return {
                "response": "Please enter a question or request (e.g. 'Find the cheapest parking' or 'Check Area A availability').",
                "agent_mode": "offline",
                "intent": "empty_input",
                "tools_called": [],
                "tool_results": None,
                "booking_status": "info_only"
            }

        # Save user message to history
        self.conversation_history.append({"role": "user", "content": user_prompt})

        tools_called: List[str] = []
        tool_results: Any = None
        agent_mode = "offline"
        intent = "general_query"
        booking_status = "info_only"
        final_response = ""
        reasoning_summary = ""

        # -------------------------------------------------------------
        # Branch 1: Online LLM Mode (if configured and available)
        # -------------------------------------------------------------
        used_online = False
        if self.provider_engine.is_online and not self.pending_action:
            llm_res = self.provider_engine.generate_response(
                user_prompt=user_prompt,
                system_instruction=SYSTEM_PROMPT,
                conversation_history=self.conversation_history,
                available_tools=AGENT_TOOLS_METADATA
            )

            if llm_res.get("success") and not llm_res.get("fallback_needed"):
                used_online = True
                agent_mode = f"online_{self.provider_engine.name}"

                # Check if LLM requested a tool execution
                if llm_res.get("tool_call"):
                    tool_call = llm_res["tool_call"]
                    tool_name = tool_call["name"]
                    tool_args = tool_call.get("arguments", {})
                    tools_called.append(tool_name)
                    intent = tool_name

                    # Enforce user_id if needed
                    if tool_name in ["create_reservation", "cancel_reservation", "get_user_reservations"]:
                        if "user_id" not in tool_args:
                            tool_args["user_id"] = self.user_id

                    # Execute the tool safely
                    exec_res = execute_tool(tool_name, tool_args)
                    tool_results = exec_res

                    # Handle confirmation state for bookings
                    if tool_name == "create_reservation" and exec_res.get("status") == "pending_confirmation":
                        self.pending_action = exec_res
                        booking_status = "pending_confirmation"
                        final_response = exec_res["confirmation_prompt"]
                        reasoning_summary = "Generated booking quote. Awaiting user confirmation."

                    elif tool_name == "cancel_reservation" and exec_res.get("status") == "pending_confirmation":
                        self.pending_action = exec_res
                        booking_status = "pending_confirmation"
                        final_response = exec_res["confirmation_prompt"]
                        reasoning_summary = "Awaiting user confirmation to execute cancellation."

                    else:
                        # Feed tool results back to LLM for final synthesis
                        synthesis_prompt = (
                            f"User requested: '{user_prompt}'.\n"
                            f"Tool '{tool_name}' executed with result:\n{json.dumps(exec_res, default=str)}.\n"
                            f"Provide a natural, clear summary answering the user's request."
                        )
                        synth_res = self.provider_engine.generate_response(
                            user_prompt=synthesis_prompt,
                            system_instruction=SYSTEM_PROMPT
                        )
                        final_response = synth_res.get("content") or str(exec_res.get("message") or exec_res.get("explanation") or exec_res)
                        reasoning_summary = f"Executed {tool_name} and synthesized response."
                else:
                    final_response = llm_res.get("content", "I am ready to help you with parking.")
                    reasoning_summary = "Direct LLM response without tool invocation."

        # -------------------------------------------------------------
        # Branch 2: Local Intelligent Fallback Mode (Offline or fallback)
        # -------------------------------------------------------------
        if not used_online:
            agent_mode = "offline_fallback"
            fallback_res = self.fallback_engine.process_turn(
                user_prompt=user_prompt,
                user_id=self.user_id,
                pending_action=self.pending_action
            )
            intent = fallback_res["intent"]
            final_response = fallback_res["response"]
            tools_called = fallback_res["tools_called"]
            tool_results = fallback_res["tool_results"]
            self.pending_action = fallback_res["pending_action"]
            booking_status = fallback_res["booking_status"]
            reasoning_summary = fallback_res["reasoning_summary"]

        # Append assistant response to history
        self.conversation_history.append({"role": "assistant", "content": final_response})

        # Persist turn in activity logger
        log_agent_turn(
            user_prompt=user_prompt,
            agent_mode=agent_mode,
            intent_detected=intent,
            tools_called=tools_called,
            tool_results=tool_results,
            recommendation_given=final_response,
            booking_status=booking_status,
            reasoning_summary=reasoning_summary,
            user_id=self.user_id
        )

        return {
            "response": final_response,
            "agent_mode": agent_mode,
            "intent": intent,
            "tools_called": tools_called,
            "tool_results": tool_results,
            "pending_action": self.pending_action,
            "booking_status": booking_status,
            "reasoning_summary": reasoning_summary
        }
