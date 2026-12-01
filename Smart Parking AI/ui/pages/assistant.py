"""
SmartPark AI - Natural Language Agent Assistant Chat Page
Provides interactive conversational interface with tool execution inspection and confirmation guardrails.
"""

import sys
import uuid
from pathlib import Path
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from agent.core import SmartParkAgent
from ui.components import render_header, render_agent_mode_badge


def get_agent_instance() -> SmartParkAgent:
    """Retrieves or creates the persistent SmartParkAgent instance in session state."""
    if "agent" not in st.session_state:
        st.session_state["agent"] = SmartParkAgent()
    return st.session_state["agent"]


def render_assistant_page():
    """Renders the conversational AI assistant chat interface."""
    agent = get_agent_instance()
    
    render_header(
        title="SmartPark Conversational Assistant",
        subtitle="Speak naturally with your AI parking agent to find spaces, check rates, predict traffic, and manage bookings.",
        icon="🤖"
    )

    # Provider status & Reset
    top_col1, top_col2 = st.columns([3, 1])
    with top_col1:
        render_agent_mode_badge(agent.provider_type, getattr(agent.provider, "model_name", "N/A"))
    with top_col2:
        if st.button("🗑️ Clear Conversation", use_container_width=True):
            st.session_state["messages"] = []
            agent.pending_confirmation = None
            agent.conversation_history = []
            st.rerun()

    # Initialize messages history
    if "messages" not in st.session_state:
        st.session_state["messages"] = [
            {
                "role": "assistant",
                "content": "👋 Hello! I am your **SmartPark AI Assistant**. How can I help you today?\n\n"
                           "You can ask me to find the cheapest slot, reserve a space, check peak-hour rates, or predict parking crowd levels!"
            }
        ]

    # Quick Suggestion Chips
    st.markdown("**💡 Quick Prompts:**")
    prompt_cols = st.columns(4)
    chips = [
        "Find cheapest parking for 2 hours",
        "Need EV charging slot near entrance",
        "Will Area A be crowded at 5 PM?",
        "Show my active reservations"
    ]
    
    clicked_chip = None
    for i, chip_text in enumerate(chips):
        with prompt_cols[i]:
            if st.button(chip_text, key=f"chip_{i}", use_container_width=True):
                clicked_chip = chip_text

    # Render Chat History
    st.markdown("---")
    for msg in st.session_state["messages"]:
        with st.chat_message(msg["role"], avatar="🚗" if msg["role"] == "user" else "🤖"):
            st.markdown(msg["content"])
            
            # If message contains tool execution logs, display viva inspector
            if "tools_used" in msg and msg["tools_used"]:
                with st.expander("🔬 Agent Decision & Tool Execution Details (Viva Inspector)", expanded=False):
                    st.markdown(f"**Intent / Provider:** `{msg.get('provider', agent.provider_type)}`")
                    st.markdown(f"**Tools Invoked ({len(msg['tools_used'])}):**")
                    for t in msg["tools_used"]:
                        res_obj = t.get("result")
                        status_str = res_obj.get("status", "OK") if isinstance(res_obj, dict) else "OK"
                        st.code(
                            f"Tool: {t.get('tool_name')}\nResult Summary: {status_str}",
                            language="yaml"
                        )

    # Multi-turn Confirmation Buttons (if pending action exists)
    if agent.pending_confirmation:
        pending = agent.pending_confirmation
        action_label = str(pending.get('action', 'action')).replace('_', ' ').title()
        slot_label = pending.get('slot_number', 'N/A')
        extra_info = (
            f"Duration: <b>{pending.get('duration_hours', 'N/A')} hours</b>"
            if pending.get("duration_hours") is not None
            else f"Code: <b>{pending.get('reservation_code', 'N/A')}</b>"
        )
        st.markdown(
            f"""
            <div style="background-color: #eff6ff; border: 1px solid #bfdbfe; padding: 12px 16px; border-radius: 8px; margin: 12px 0;">
                <span style="font-weight: 700; color: #1e40af;">⚠️ Explicit Confirmation Required</span>
                <p style="margin: 4px 0 0 0; font-size: 0.9rem; color: #1e3a8a;">
                    Action: <b>{action_label}</b> | 
                    Slot: <b>{slot_label}</b> | 
                    {extra_info}
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )
        conf_col1, conf_col2 = st.columns(2)
        with conf_col1:
            if st.button("✅ Yes, Confirm & Proceed", type="primary", use_container_width=True):
                handle_user_turn("yes, please confirm", agent)
                st.rerun()
        with conf_col2:
            if st.button("❌ No, Cancel Request", use_container_width=True):
                handle_user_turn("no, cancel it", agent)
                st.rerun()

    # Chat Input Box
    user_input = st.chat_input("Type your parking request or question here...")
    
    # Trigger message handling if input or quick chip clicked
    prompt_to_send = user_input or clicked_chip
    if prompt_to_send:
        handle_user_turn(prompt_to_send, agent)
        st.rerun()


def handle_user_turn(user_text: str, agent: SmartParkAgent):
    """Processes a user input turn and appends messages to session history."""
    st.session_state["messages"].append({"role": "user", "content": user_text})
    
    # Run the intelligent agent
    user_id = st.session_state.get("current_user_id", 1)
    response_data = agent.run(user_text, user_id=user_id)
    
    st.session_state["messages"].append({
        "role": "assistant",
        "content": response_data.get("response", "I could not process your request."),
        "tools_used": response_data.get("tools_used", []),
        "provider": response_data.get("provider", agent.provider_type)
    })
