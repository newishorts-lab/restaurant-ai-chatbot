"""Intent routing and verified, database-backed chatbot answers."""

import logging
import re
import sqlite3
from difflib import get_close_matches
from typing import Dict, List, Optional, Sequence, Tuple

from backend import ai_engine, database
from backend.validator import validate_recommendation_ids, validate_response

LOGGER = logging.getLogger(__name__)

CATEGORY_WORDS = {
    "Pizza": ("pizza", "pizzas"),
    "Burgers": ("burger", "burgers"),
    "Pasta": ("pasta", "pastas", "spaghetti"),
    "Indian": ("indian", "curry", "biryani", "naan", "paneer", "tikka", "dal"),
    "Desserts": ("dessert", "desserts", "sweet", "ice cream", "brownie", "cake"),
    "Drinks": ("drink", "drinks", "beverage", "beverages", "juice", "coffee", "tea"),
}
FOOD_WORDS = (
    "menu", "food", "dish", "dishes", "eat", "meal", "hungry", "price", "cost",
    "cheapest", "cheaper", "budget", "recommend", "suggest", "try", "available",
    "vegetarian", "non-vegetarian", "non vegetarian", "nonveg", "non-veg", "veg",
    "chicken", "mutton", "fish", "egg",
)


def _category_in(text: str) -> Optional[str]:
    for category, words in CATEGORY_WORDS.items():
        if any(re.search(r"\b" + re.escape(word) + r"\b", text) for word in words):
            return category
    return None


def _diet_in(text: str) -> Tuple[Optional[bool], bool]:
    if re.search(r"\b(non[- ]?veg(?:etarian)?|chicken|mutton|fish|egg)\b", text):
        return None, True
    if re.search(r"\b(veg(?:etarian)?|paneer)\b", text):
        return True, False
    return None, False


def _budget_in(text: str) -> Optional[float]:
    match = re.search(
        r"(?:under|below|within|up\s*to|upto|less\s+than|budget(?:\s+(?:of|is))?"
        r"|for|with)\s*(?:₹|rs\.?\s*)?(\d{2,5})\b",
        text,
        re.I,
    )
    return float(match.group(1)) if match else None


def _history_context(history: Sequence[Dict[str, str]]) -> str:
    prior = [
        message.get("content", "")
        for message in history[-6:]
        if message.get("role") == "user"
    ]
    return " ".join(prior[-3:]).lower()


def _find_info_intent(text: str) -> Optional[str]:
    if any(word in text for word in ("hour", "timing", "open", "close", "when")):
        return "hours"
    if any(word in text for word in ("address", "location", "where")):
        return "address"
    if any(word in text for word in ("phone", "contact", "call", "number")):
        return "phone"
    if any(word in text for word in ("deliver", "delivery", "takeaway")):
        return "delivery"
    if any(word in text for word in ("payment", "pay", "cash", "upi", "card")):
        return "payment"
    return None


def _restaurant_answer(intent: str, info: Dict) -> str:
    if intent == "hours":
        return (
            "Foodie Corner is open from "
            + info["opening_time"]
            + " to "
            + info["closing_time"]
            + "."
        )
    if intent == "address":
        return "You can find Foodie Corner at " + info["address"] + "."
    if intent == "phone":
        return "You can contact Foodie Corner at " + info["phone"] + "."
    if intent == "delivery":
        if info["delivery_available"]:
            return "Yes, Foodie Corner offers delivery."
        return "Foodie Corner does not currently list delivery as available."
    return "Foodie Corner accepts " + info["accepted_payment_methods"] + "."


def _faq_answer(question: str, faqs: List[Dict]) -> Optional[str]:
    words = set(re.findall(r"[a-z]+", question.lower()))
    ignored = {"what", "when", "where", "does", "can", "you", "your", "the", "is"}
    words -= ignored
    best_answer = None
    best_score = 0
    for faq in faqs:
        faq_words = set(re.findall(r"[a-z]+", faq["question"].lower())) - ignored
        score = len(words & faq_words)
        if score > best_score:
            best_score = score
            best_answer = faq["answer"]
    return best_answer if best_score >= 2 else None


def _format_items(items: List[Dict], intro: str) -> str:
    if not items:
        return (
            "I couldn't find an available menu item matching those filters. "
            "Try a different category or a larger budget."
        )
    lines = [intro]
    for item in items:
        diet = "Vegetarian" if item["is_vegetarian"] else "Non-vegetarian"
        lines.append(
            "- "
            + item["item_name"]
            + " ("
            + item["category"]
            + ", "
            + diet
            + ") — ₹"
            + format(float(item["price"]), ".0f")
        )
    return "\n".join(lines)


def _match_item(question: str, menu: List[Dict]) -> Optional[Dict]:
    normalized = question.lower()
    for item in menu:
        if item["item_name"].lower() in normalized:
            return item
    names = {item["item_name"]: item for item in menu}
    words = re.findall(r"[a-z]+", normalized)
    for size in (3, 2, 1):
        phrases = [" ".join(words[index:index + size]) for index in range(len(words) - size + 1)]
        for phrase in phrases:
            match = get_close_matches(phrase, names, n=1, cutoff=0.82)
            if match:
                return names[match[0]]
    return None


def _info_answer(intent: str, info: Dict) -> str:
    return _restaurant_answer(intent, info)


def respond(
    message: str,
    history: Optional[Sequence[Dict[str, str]]] = None,
    conversation_id: Optional[str] = None,
) -> str:
    """Answer one message, using SQL for facts and Groq only for selections."""
    if not message or not message.strip():
        return "Please type a question and I'll be happy to help."

    history = history or []
    current = message.strip().lower()
    context = _history_context(history)
    combined = current + " " + context

    try:
        info = database.get_restaurant_info()
        menu = database.get_menu()
        faqs = database.get_faqs()
    except sqlite3.Error:
        LOGGER.exception("Could not read the Foodie Corner database.")
        return (
            "I can't read the restaurant database right now. Please run "
            "`python setup_database.py` from the project folder and try again."
        )

    if current in ("hi", "hello", "hey", "good morning", "good evening"):
        answer = (
            "Hi! Welcome to Foodie Corner. Ask me about our menu, prices, "
            "opening hours, delivery, or payment methods."
        )
    else:
        info_intent = _find_info_intent(current)
        if info_intent:
            answer = _info_answer(info_intent, info)
        else:
            faq = _faq_answer(current, faqs)
            category = _category_in(combined)
            vegetarian_only, non_vegetarian_only = _diet_in(combined)
            budget = _budget_in(current)
            if budget is None:
                budget = _budget_in(context)

            item = _match_item(current, menu)
            food_request = (
                item is not None
                or category is not None
                or any(word in combined for word in FOOD_WORDS)
            )
            if faq and not food_request:
                answer = faq
            elif not food_request:
                answer = (
                    "I'm Foodie Corner's assistant, so I can help with our menu, "
                    "prices, food suggestions, hours, address, delivery, and payments."
                )
            elif item and any(word in current for word in ("price", "cost", "how much")):
                answer = (
                    item["item_name"]
                    + " costs ₹"
                    + format(float(item["price"]), ".0f")
                    + "."
                )
            else:
                try:
                    matching = database.get_menu(
                        category=category,
                        vegetarian_only=vegetarian_only,
                        non_vegetarian_only=non_vegetarian_only,
                        max_price=budget,
                    )
                except sqlite3.Error:
                    LOGGER.exception("Could not filter the Foodie Corner menu.")
                    return (
                        "I can't search the menu database right now. Please run "
                        "`python setup_database.py` from the project folder and try again."
                    )
                cheapest = any(
                    word in current for word in ("cheapest", "lowest price", "least expensive")
                )
                recommendation = any(
                    word in current
                    for word in ("recommend", "suggest", "what should", "what can i try", "try")
                ) or budget is not None

                if item and not category and vegetarian_only is None and not non_vegetarian_only:
                    matching = [item]
                if cheapest and matching:
                    matching = [min(matching, key=lambda row: row["price"])]
                    answer = _format_items(matching, "The least expensive match is:")
                elif recommendation:
                    try:
                        selected_ids = ai_engine.choose_recommendations(
                            message, history, matching
                        )
                        valid, _reason = validate_recommendation_ids(
                            selected_ids,
                            matching,
                            vegetarian_only=vegetarian_only is True,
                            non_vegetarian_only=non_vegetarian_only,
                            max_price=budget,
                        )
                        if not valid:
                            LOGGER.warning("Groq recommendation failed validation: %s", _reason)
                            raise ai_engine.AIEngineError(
                                "Groq's selection did not match verified menu data."
                            )
                        by_id = {row["item_id"]: row for row in matching}
                        selected = [by_id[item_id] for item_id in selected_ids]
                        if not selected:
                            selected = matching[:3]
                        answer = _format_items(
                            selected, "Here are a few options that fit your request:"
                        )
                    except ai_engine.AIEngineError as error:
                        LOGGER.info("Using SQL-only recommendations: %s", error)
                        answer = _format_items(
                            matching[:3],
                            "Here are verified menu matches. "
                            "AI recommendations are unavailable, so these are basic database "
                            "matches rather than AI-ranked suggestions:",
                        )
                else:
                    if cheapest and not matching:
                        answer = _format_items(matching, "The least expensive match is:")
                    elif category or vegetarian_only is not None or non_vegetarian_only:
                        answer = _format_items(
                            matching,
                            "Here are the available menu items that match:",
                        )
                    elif item:
                        answer = _format_items([item], "Here is that menu item:")
                    else:
                        answer = _format_items(
                            matching[:8], "Here are some available items from our menu:"
                        )

                allowed = matching
                if item and item not in matching:
                    allowed = [item]
                valid, reason = validate_response(answer, allowed, menu)
                if not valid:
                    LOGGER.error("Database-built response failed validation: %s", reason)
                    answer = (
                        "I couldn't safely verify that menu response. Please ask about "
                        "a specific menu category or contact Foodie Corner."
                    )

    if conversation_id:
        try:
            database.save_chat_exchange(conversation_id, message.strip(), answer)
        except sqlite3.Error:
            LOGGER.exception("Could not save this conversation to the database.")
            answer += (
                "\n\nI couldn't save this exchange to local chat history, "
                "but the answer above is still available."
            )
    return answer
