"""Offline tests for the database and verified chatbot behavior."""

import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend import ai_engine, chatbot, database
from backend.validator import validate_recommendation_ids, validate_response
from setup_database import initialize_database


class RestaurantChatbotTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test.db"
        self.original_database_path = database.DATABASE_PATH
        database.DATABASE_PATH = self.db_path
        initialize_database(self.db_path)

    def tearDown(self):
        database.DATABASE_PATH = self.original_database_path
        self.temp_dir.cleanup()

    def test_setup_is_idempotent(self):
        initialize_database(self.db_path)
        with sqlite3.connect(str(self.db_path)) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM menu").fetchone()[0], 20)
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM faq").fetchone()[0], 5)

    def test_sql_filters_vegetarian_pizza_under_budget(self):
        items = database.get_menu(
            category="Pizza", vegetarian_only=True, max_price=300
        )
        self.assertEqual([item["item_name"] for item in items], [
            "Margherita Pizza", "Farmhouse Pizza"
        ])

    def test_restaurant_information_lookup(self):
        self.assertEqual(database.get_restaurant_info()["restaurant_name"], "Foodie Corner")

    def test_database_error_has_an_understandable_answer(self):
        with patch.object(
            chatbot.database,
            "get_restaurant_info",
            side_effect=sqlite3.DatabaseError("test database failure"),
        ):
            answer = chatbot.respond("What pizzas do you have?")
        self.assertIn("database right now", answer)
        self.assertIn("setup_database.py", answer)

    def test_opening_hours_answer_comes_from_database(self):
        self.assertIn("11:00 AM to 10:30 PM", chatbot.respond("What are your hours?"))

    def test_vegetarian_menu_answer_comes_from_sql(self):
        answer = chatbot.respond("Show me vegetarian pizzas")
        self.assertIn("Margherita Pizza", answer)
        self.assertNotIn("Chicken Tikka Pizza", answer)

    def test_cheapest_follow_up_remembers_previous_filters(self):
        history = [{"role": "user", "content": "Show me vegetarian pizzas"}]
        answer = chatbot.respond("Which is the cheapest?", history)
        self.assertIn("Margherita Pizza", answer)
        self.assertIn("₹199", answer)

    def test_empty_message_is_handled(self):
        self.assertIn("type a question", chatbot.respond("  ").lower())

    def test_unrelated_question_is_gently_redirected(self):
        answer = chatbot.respond("How do I repair a bicycle?")
        self.assertIn("Foodie Corner", answer)

    def test_category_matching_does_not_match_inside_other_words(self):
        self.assertIsNone(chatbot._category_in("steak"))

    def test_recommendation_uses_sql_fallback_when_ollama_is_down(self):
        with patch.object(
            chatbot.ai_engine,
            "choose_recommendations",
            side_effect=ai_engine.AIEngineError("offline"),
        ):
            answer = chatbot.respond("Recommend a vegetarian pizza under 300")
        self.assertIn("basic database matches", answer)
        self.assertIn("₹199", answer)
        self.assertNotIn("Chicken Tikka Pizza", answer)

    def test_validator_rejects_an_item_outside_sql_candidates(self):
        candidates = database.get_menu(category="Pizza", vegetarian_only=True)
        valid, _reason = validate_recommendation_ids(
            [next(item["item_id"] for item in database.get_menu() if item["item_name"] == "Chicken Tikka Pizza")],
            candidates,
            vegetarian_only=True,
        )
        self.assertFalse(valid)

    def test_response_validator_rejects_unverified_price(self):
        menu = database.get_menu()
        margherita = [item for item in menu if item["item_name"] == "Margherita Pizza"]
        valid, _reason = validate_response("Margherita Pizza costs ₹999.", margherita, menu)
        self.assertFalse(valid)


if __name__ == "__main__":
    unittest.main()
