"""Checks that displayed menu claims agree with verified SQLite records."""

import re
from typing import Dict, List, Optional, Sequence, Tuple


def validate_recommendation_ids(
    item_ids: Sequence[int],
    candidates: List[Dict],
    vegetarian_only: bool = False,
    non_vegetarian_only: bool = False,
    max_price: Optional[float] = None,
) -> Tuple[bool, str]:
    """Reject IDs or properties that are not supported by the SQL results."""
    allowed = {item["item_id"]: item for item in candidates}
    if len(item_ids) > 3 or len(set(item_ids)) != len(item_ids):
        return False, "The recommendation did not contain a valid number of dishes."
    for item_id in item_ids:
        item = allowed.get(item_id)
        if item is None:
            return False, "The recommendation selected a dish outside the SQL results."
        if vegetarian_only and not item["is_vegetarian"]:
            return False, "The recommendation did not match the vegetarian filter."
        if non_vegetarian_only and item["is_vegetarian"]:
            return False, "The recommendation did not match the non-vegetarian filter."
        if max_price is not None and item["price"] > max_price:
            return False, "The recommendation exceeded the requested budget."
    return True, ""


def validate_response(
    text: str, allowed_items: List[Dict], all_menu_items: List[Dict]
) -> Tuple[bool, str]:
    """Check any known dish names and rupee amounts against allowed SQL rows."""
    allowed_ids = {item["item_id"] for item in allowed_items}
    for item in all_menu_items:
        if re.search(r"\b" + re.escape(item["item_name"]) + r"\b", text, re.I):
            if item["item_id"] not in allowed_ids:
                return False, "The response mentioned a dish outside its verified data."

    allowed_prices = {round(float(item["price"]), 2) for item in allowed_items}
    claimed_prices = re.findall(
        r"(?:₹|Rs\.?\s*)\s*([\d,]+(?:\.\d{1,2})?)", text, re.I
    )
    for claimed in claimed_prices:
        amount = float(claimed.replace(",", ""))
        if round(amount, 2) not in allowed_prices:
            return False, "The response mentioned a price outside its verified data."
    return True, ""
