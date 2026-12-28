"""Small, parameterized SQLite queries used by the chatbot and interface."""

import sqlite3
from typing import Dict, List, Optional

from config.settings import DATABASE_PATH


def get_connection() -> sqlite3.Connection:
    """Open the restaurant database and return rows that can be read by name."""
    connection = sqlite3.connect(str(DATABASE_PATH))
    connection.row_factory = sqlite3.Row
    return connection


def get_menu(
    category: Optional[str] = None,
    vegetarian_only: Optional[bool] = None,
    max_price: Optional[float] = None,
    non_vegetarian_only: bool = False,
) -> List[Dict]:
    """Return available dishes that match the supplied, optional filters."""
    clauses = ["is_available = 1"]
    values = []
    if category:
        clauses.append("LOWER(category) = LOWER(?)")
        values.append(category)
    if vegetarian_only is True:
        clauses.append("is_vegetarian = 1")
    elif non_vegetarian_only:
        clauses.append("is_vegetarian = 0")
    if max_price is not None:
        clauses.append("price <= ?")
        values.append(max_price)

    query = (
        "SELECT item_id, item_name, category, description, price, "
        "is_vegetarian, is_available FROM menu WHERE "
        + " AND ".join(clauses)
        + " ORDER BY category, price, item_name"
    )
    with get_connection() as connection:
        return [dict(row) for row in connection.execute(query, values).fetchall()]


def get_restaurant_info() -> Dict:
    """Return the single restaurant information record."""
    with get_connection() as connection:
        row = connection.execute(
            "SELECT restaurant_name, address, phone, opening_time, closing_time, "
            "delivery_available, accepted_payment_methods "
            "FROM restaurant_info ORDER BY restaurant_name LIMIT 1"
        ).fetchone()
    if row is None:
        raise sqlite3.DatabaseError("Restaurant information has not been set up.")
    return dict(row)


def get_faqs() -> List[Dict]:
    """Return the FAQ entries for simple local matching."""
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT question, answer FROM faq ORDER BY question"
        ).fetchall()
    return [dict(row) for row in rows]


def save_chat_exchange(
    conversation_id: str, customer_message: str, bot_response: str
) -> None:
    """Save one exchange for a later database-backed conversation record."""
    with get_connection() as connection:
        connection.execute(
            "INSERT INTO chat_history "
            "(conversation_id, customer_message, bot_response) VALUES (?, ?, ?)",
            (conversation_id, customer_message, bot_response),
        )

