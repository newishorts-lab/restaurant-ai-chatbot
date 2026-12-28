
"""Connection to the Groq AI service."""

import json
from typing import Dict, List, Sequence

import requests

from config.settings import GROQ_API_KEY, GROQ_API_URL, GROQ_MODEL
from backend.prompts import RECOMMENDATION_SYSTEM_PROMPT


class AIEngineError(RuntimeError):
    """A clear, user-actionable problem with the AI service."""


def check_groq() -> Dict:
    """Check whether Groq is reachable and the configured model is available."""
    if not GROQ_API_KEY:
        return {
            "available": False,
            "model_ready": False,
            "error": "GROQ_API_KEY is not configured.",
        }

    try:
        response = requests.get(
            GROQ_API_URL + "/models",
            headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
            timeout=10,
        )
        response.raise_for_status()
        models = response.json().get("data", [])
    except (requests.RequestException, ValueError) as error:
        return {
            "available": False,
            "model_ready": False,
            "error": str(error),
        }

    model_names = [model.get("id", "") for model in models]
    ready = GROQ_MODEL in model_names

    return {
        "available": True,
        "model_ready": ready,
        "error": "",
        "models": model_names,
    }


def choose_recommendations(
    question: str, history: Sequence[Dict[str, str]], candidates: List[Dict]
) -> List[int]:
    """Ask Groq to select candidate IDs from verified database records."""
    if not candidates:
        return []

    if not GROQ_API_KEY or not GROQ_MODEL:
        raise AIEngineError(
            "Groq is not configured. Check GROQ_API_KEY and GROQ_MODEL."
        )

    conversation = [
        {"role": message["role"], "content": message["content"]}
        for message in history[-6:]
        if message.get("role") in ("user", "assistant")
        and isinstance(message.get("content"), str)
    ]

    candidate_data = [
        {
            "item_id": item["item_id"],
            "item_name": item["item_name"],
            "category": item["category"],
            "description": item["description"],
            "price": item["price"],
            "is_vegetarian": bool(item["is_vegetarian"]),
        }
        for item in candidates
    ]

    conversation.append(
        {
            "role": "user",
            "content": (
                "Customer request: "
                + question
                + "\nAvailable verified menu records:\n"
                + json.dumps(candidate_data, ensure_ascii=False)
                + "\nSelect matching item_ids."
            ),
        }
    )

    try:
        response = requests.post(
            GROQ_API_URL + "/chat/completions",
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": GROQ_MODEL,
                "messages": [
                    {"role": "system", "content": RECOMMENDATION_SYSTEM_PROMPT}
                ]
                + conversation,
                "temperature": 0.1,
                "max_tokens": 150,
                "response_format": {"type": "json_object"},
            },
            timeout=(10, 45),
        )
        response.raise_for_status()
        body = response.json()
        content = body["choices"][0]["message"]["content"]
        result = json.loads(content)

    except (requests.RequestException, ValueError, TypeError, KeyError, IndexError) as error:
        raise AIEngineError(
            "Groq could not complete the recommendation. Check your API "
            "configuration, model availability, and usage limits."
        ) from error

    ids = result.get("item_ids") if isinstance(result, dict) else None

    if not isinstance(ids, list) or any(type(item_id) is not int for item_id in ids):
        raise AIEngineError("Groq returned an unreadable recommendation.")

    return ids
