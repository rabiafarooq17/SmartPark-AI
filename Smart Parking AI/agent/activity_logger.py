"""
SmartPark AI - Agent Activity Logger
=============================================================================
Records observable agent interactions for viva auditing and UI display:
- User request
- Detected intent
- Tools selected and executed
- Tool execution results
- Final recommendation
- Booking / cancellation confirmation status

ACADEMIC & PRIVACY NOTES:
- Only records observable actions and explicit inputs/outputs.
- Strictly strips API keys, passwords, or sensitive tokens.
- Does NOT claim to capture hidden internal weights or private model states.
=============================================================================
"""

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.queries import (
    get_recent_activity_logs as db_get_recent_logs,
    log_agent_activity as db_log_agent_activity
)

# In-memory session log buffer for fast UI display during live chats
_SESSION_LOGS: List[Dict[str, Any]] = []


def sanitize_data(data: Any) -> Any:
    """
    Recursively removes sensitive information (passwords, API keys) from logged data.
    """
    sensitive_keys = {"api_key", "password", "token", "secret", "auth", "gemini_api_key", "openai_api_key"}
    if isinstance(data, dict):
        sanitized = {}
        for k, v in data.items():
            if any(s in str(k).lower() for s in sensitive_keys):
                sanitized[k] = "[REDACTED]"
            else:
                sanitized[k] = sanitize_data(v)
        return sanitized
    elif isinstance(data, list):
        return [sanitize_data(item) for item in data]
    return data


def log_agent_turn(
    user_prompt: str,
    agent_mode: str,
    intent_detected: str,
    tools_called: List[str],
    tool_results: Any,
    recommendation_given: str,
    booking_status: str = "info_only",
    reasoning_summary: str = "",
    user_id: Optional[int] = None
) -> Dict[str, Any]:
    """
    Persists observable agent action to both SQLite database and in-memory buffer.
    """
    # 1. Sanitize observable details
    clean_prompt = sanitize_data(user_prompt)
    clean_results = sanitize_data(tool_results)

    # 2. Persist to SQLite
    db_id = None
    try:
        db_id = db_log_agent_activity(
            user_prompt=str(clean_prompt),
            agent_mode=agent_mode,
            intent_detected=intent_detected,
            tools_called=tools_called,
            tool_results=clean_results,
            recommendation_given=recommendation_given,
            booking_status=booking_status,
            reasoning_summary=reasoning_summary,
            user_id=user_id
        )
    except Exception as e:
        print(f"[ActivityLogger] Warning: DB persistence failed: {e}")

    # 3. Cache in memory for Streamlit session
    log_entry = {
        "id": db_id or len(_SESSION_LOGS) + 1,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "user_prompt": clean_prompt,
        "agent_mode": agent_mode,
        "intent_detected": intent_detected,
        "tools_called": tools_called,
        "tool_results": clean_results,
        "recommendation_given": recommendation_given,
        "booking_status": booking_status,
        "reasoning_summary": reasoning_summary,
        "user_id": user_id
    }
    _SESSION_LOGS.insert(0, log_entry)

    # Keep memory buffer bounded
    if len(_SESSION_LOGS) > 100:
        _SESSION_LOGS.pop()

    return log_entry


def get_recent_activity_logs(limit: int = 15) -> List[Dict[str, Any]]:
    """
    Retrieves recent logs from SQLite, falling back to in-memory session logs.
    """
    try:
        db_records = db_get_recent_logs(limit=limit)
        if db_records:
            return db_records
    except Exception:
        pass
    return _SESSION_LOGS[:limit]


def clear_session_logs():
    """Clears in-memory session logs."""
    global _SESSION_LOGS
    _SESSION_LOGS = []
