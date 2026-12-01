"""
SmartPark AI - Configurable LLM Provider Interface
=============================================================================
Supports:
1. Google Gemini API (REST)
2. OpenAI API (REST)
3. Offline Provider (Zero-cost local intelligent mode)

ACADEMIC & SECURITY RULES:
- API keys are read strictly from environment variables (.env).
- If no API key is present, it reports offline mode honestly.
- Never falsely claims an LLM was used when falling back to offline logic.
=============================================================================
"""

import json
import os
import sys
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, List, Optional

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import requests
from config import GEMINI_API_KEY, LLM_PROVIDER, OPENAI_API_KEY


class BaseLLMProvider(ABC):
    """Abstract base class for all LLM providers."""
    
    def __init__(self, name: str, is_online: bool = False):
        self.name = name
        self.is_online = is_online

    @abstractmethod
    def generate_response(
        self,
        user_prompt: str,
        system_instruction: str = "",
        conversation_history: Optional[List[Dict[str, str]]] = None,
        available_tools: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Sends prompt to the provider and returns structured response.
        Expected return dict:
        {
            "success": bool,
            "provider": str,
            "is_online_llm": bool,
            "content": str,
            "tool_call": Optional[Dict[str, Any]],  # {"name": "...", "arguments": {...}}
            "raw_response": Any,
            "error": Optional[str]
        }
        """
        pass


class OfflineLLMProvider(BaseLLMProvider):
    """
    Offline Provider used when no API key is provided or offline mode is chosen.
    Signals that local symbolic/heuristic reasoning should be used.
    """
    
    def __init__(self, reason: str = "Offline mode active (Zero-cost viva demo)"):
        super().__init__(name="offline", is_online=False)
        self.reason = reason

    def generate_response(
        self,
        user_prompt: str,
        system_instruction: str = "",
        conversation_history: Optional[List[Dict[str, str]]] = None,
        available_tools: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        return {
            "success": True,
            "provider": "offline",
            "is_online_llm": False,
            "content": "",
            "tool_call": None,
            "fallback_needed": True,
            "reason": self.reason
        }


class GeminiProvider(BaseLLMProvider):
    """
    Google Gemini REST API Integration.
    """
    
    def __init__(self, api_key: str, model: str = "gemini-1.5-flash"):
        super().__init__(name="gemini", is_online=True)
        self.api_key = api_key
        self.model = model
        self.endpoint = (
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
            f"?key={self.api_key}"
        )

    def generate_response(
        self,
        user_prompt: str,
        system_instruction: str = "",
        conversation_history: Optional[List[Dict[str, str]]] = None,
        available_tools: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        if not self.api_key:
            return {
                "success": False,
                "provider": "gemini",
                "is_online_llm": False,
                "fallback_needed": True,
                "error": "Gemini API key is not configured in .env."
            }

        headers = {"Content-Type": "application/json"}
        contents = []

        # Add history if provided
        if conversation_history:
            for msg in conversation_history[-6:]:
                role = "user" if msg.get("role") == "user" else "model"
                contents.append({"role": role, "parts": [{"text": msg.get("content", "")}]})

        # Add current user prompt
        contents.append({"role": "user", "parts": [{"text": user_prompt}]})

        payload: Dict[str, Any] = {"contents": contents}

        if system_instruction:
            payload["systemInstruction"] = {"parts": [{"text": system_instruction}]}

        # Add function calling tools if specified
        if available_tools:
            function_declarations = [
                {
                    "name": t["name"],
                    "description": t["description"],
                    "parameters": t.get("parameters", {})
                }
                for t in available_tools
            ]
            payload["tools"] = [{"functionDeclarations": function_declarations}]

        try:
            response = requests.post(self.endpoint, headers=headers, json=payload, timeout=12.0)
            if response.status_code != 200:
                return {
                    "success": False,
                    "provider": "gemini",
                    "is_online_llm": True,
                    "fallback_needed": True,
                    "error": f"Gemini API HTTP {response.status_code}: {response.text[:200]}"
                }

            data = response.json()
            candidates = data.get("candidates", [])
            if not candidates:
                return {
                    "success": False,
                    "provider": "gemini",
                    "is_online_llm": True,
                    "fallback_needed": True,
                    "error": "No candidates returned by Gemini."
                }

            parts = candidates[0].get("content", {}).get("parts", [])
            text_content = ""
            tool_call = None

            for part in parts:
                if "text" in part:
                    text_content += part["text"]
                if "functionCall" in part:
                    fn = part["functionCall"]
                    tool_call = {
                        "name": fn.get("name"),
                        "arguments": fn.get("args", {})
                    }

            return {
                "success": True,
                "provider": "gemini",
                "is_online_llm": True,
                "content": text_content.strip(),
                "tool_call": tool_call,
                "fallback_needed": False
            }

        except Exception as e:
            return {
                "success": False,
                "provider": "gemini",
                "is_online_llm": False,
                "fallback_needed": True,
                "error": f"Gemini API connection error: {str(e)}"
            }


class OpenAIProvider(BaseLLMProvider):
    """
    OpenAI Chat Completions API Integration.
    """
    
    def __init__(self, api_key: str, model: str = "gpt-4o-mini"):
        super().__init__(name="openai", is_online=True)
        self.api_key = api_key
        self.model = model
        self.endpoint = "https://api.openai.com/v1/chat/completions"

    def generate_response(
        self,
        user_prompt: str,
        system_instruction: str = "",
        conversation_history: Optional[List[Dict[str, str]]] = None,
        available_tools: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        if not self.api_key:
            return {
                "success": False,
                "provider": "openai",
                "is_online_llm": False,
                "fallback_needed": True,
                "error": "OpenAI API key is not configured in .env."
            }

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }

        messages = []
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})

        if conversation_history:
            for msg in conversation_history[-6:]:
                messages.append({"role": msg.get("role", "user"), "content": msg.get("content", "")})

        messages.append({"role": "user", "content": user_prompt})

        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.3
        }

        if available_tools:
            payload["tools"] = [{"type": "function", "function": t} for t in available_tools]

        try:
            response = requests.post(self.endpoint, headers=headers, json=payload, timeout=12.0)
            if response.status_code != 200:
                return {
                    "success": False,
                    "provider": "openai",
                    "is_online_llm": True,
                    "fallback_needed": True,
                    "error": f"OpenAI API HTTP {response.status_code}: {response.text[:200]}"
                }

            data = response.json()
            choice = data["choices"][0]["message"]
            text_content = choice.get("content") or ""
            tool_call = None

            if choice.get("tool_calls"):
                fn_call = choice["tool_calls"][0]["function"]
                try:
                    args = json.loads(fn_call.get("arguments", "{}"))
                except Exception:
                    args = {}
                tool_call = {
                    "name": fn_call.get("name"),
                    "arguments": args
                }

            return {
                "success": True,
                "provider": "openai",
                "is_online_llm": True,
                "content": text_content.strip(),
                "tool_call": tool_call,
                "fallback_needed": False
            }

        except Exception as e:
            return {
                "success": False,
                "provider": "openai",
                "is_online_llm": False,
                "fallback_needed": True,
                "error": f"OpenAI API connection error: {str(e)}"
            }


def get_llm_provider(force_provider: Optional[str] = None) -> BaseLLMProvider:
    """
    Factory function: returns configured LLM provider or offline fallback.
    """
    provider_type = (force_provider or LLM_PROVIDER or "offline").lower().strip()

    if provider_type == "gemini":
        if GEMINI_API_KEY and len(GEMINI_API_KEY.strip()) > 10:
            return GeminiProvider(api_key=GEMINI_API_KEY.strip())
        return OfflineLLMProvider(reason="Gemini provider selected but GEMINI_API_KEY is empty in .env.")

    elif provider_type == "openai":
        if OPENAI_API_KEY and len(OPENAI_API_KEY.strip()) > 10:
            return OpenAIProvider(api_key=OPENAI_API_KEY.strip())
        return OfflineLLMProvider(reason="OpenAI provider selected but OPENAI_API_KEY is empty in .env.")

    return OfflineLLMProvider(reason="LLM_PROVIDER set to 'offline' (Zero-cost local intelligent mode).")
