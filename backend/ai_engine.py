"""Connection to the locally running Ollama service."""

import json
from typing import Dict, List, Sequence

import requests

from config.settings import OLLAMA_MODEL, OLLAMA_URL
from backend.prompts import RECOMMENDATION_SYSTEM_PROMPT


class AIEngineError(RuntimeError):
    """A clear, user-actionable problem with the local AI service."""


def check_ollama() -> Dict:
    """Report whether Ollama is reachable and the configured model is present."""
    try:
        response = requests.get(OLLAMA_URL + "/api/tags", timeout=1.5)
        response.raise_for_status()
        models = response.json().get("models", [])
    except (requests.RequestException, ValueError) as error:
        return {"available": False, "model_ready": False, "error": str(error)}

    model_names = [model.get("name", "") for model in models]
    ready = any(
        name == OLLAMA_MODEL or name.startswith(OLLAMA_MODEL + ":")
        for name in model_names
    )
    return {
        "available": True,
        "model_ready": ready,
        "error": "",
        "models": model_names,
    }


def choose_recommendations(
    question: str, history: Sequence[Dict[str, str]], candidates: List[Dict]
) -> List[int]:
    """Ask Ollama to select candidate IDs; it never creates menu facts."""
    if not candidates:
        return []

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
            OLLAMA_URL + "/api/chat",
            json={
                "model": OLLAMA_MODEL,
                "messages": [
                    {"role": "system", "content": RECOMMENDATION_SYSTEM_PROMPT}
                ]
                + conversation,
                "format": "json",
                "stream": False,
                "options": {"temperature": 0.1, "num_predict": 100},
            },
            timeout=(2, 45),
        )
        response.raise_for_status()
        body = response.json()
        content = body.get("message", {}).get("content", "")
        result = json.loads(content)
    except (requests.RequestException, ValueError, TypeError, KeyError) as error:
        raise AIEngineError(
            "Ollama could not complete the recommendation. Check that Ollama is "
            "running and that the configured model is installed."
        ) from error

    ids = result.get("item_ids") if isinstance(result, dict) else None
    if not isinstance(ids, list) or any(type(item_id) is not int for item_id in ids):
        raise AIEngineError("Ollama returned an unreadable recommendation.")
    return ids

