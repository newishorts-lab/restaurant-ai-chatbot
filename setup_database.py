"""Create the SQLite tables and insert sample data without duplicating it."""

import sqlite3
from pathlib import Path
from typing import Optional, Union

from config.settings import DATABASE_PATH

MENU_ITEMS = [
    ("Margherita Pizza", "Pizza", "Classic tomato, mozzarella, and basil.", 199, 1, 1),
    ("Farmhouse Pizza", "Pizza", "Bell pepper, onion, mushroom, and tomato.", 299, 1, 1),
    ("Paneer Tikka Pizza", "Pizza", "Tandoori paneer with peppers and onion.", 329, 1, 1),
    ("Chicken Tikka Pizza", "Pizza", "Tandoori chicken with mozzarella.", 359, 0, 1),
    ("Classic Veg Burger", "Burgers", "Crispy vegetable patty with lettuce.", 149, 1, 1),
    ("Paneer Crunch Burger", "Burgers", "Spiced paneer patty with mint sauce.", 189, 1, 1),
    ("Chicken Burger", "Burgers", "Grilled chicken with lettuce and sauce.", 219, 0, 1),
    ("Alfredo Pasta", "Pasta", "Creamy white sauce pasta with herbs.", 249, 1, 1),
    ("Arrabbiata Pasta", "Pasta", "Penne in a spicy tomato and garlic sauce.", 229, 1, 1),
    ("Chicken Alfredo Pasta", "Pasta", "Creamy pasta with grilled chicken.", 299, 0, 1),
    ("Paneer Butter Masala", "Indian", "Paneer in a mildly spiced tomato gravy.", 279, 1, 1),
    ("Dal Tadka", "Indian", "Yellow lentils tempered with cumin and garlic.", 179, 1, 1),
    ("Veg Biryani", "Indian", "Fragrant rice with vegetables and whole spices.", 229, 1, 1),
    ("Chicken Biryani", "Indian", "Basmati rice with spiced chicken.", 299, 0, 1),
    ("Gulab Jamun", "Desserts", "Soft milk dumplings in rose syrup.", 99, 1, 1),
    ("Chocolate Brownie", "Desserts", "Warm chocolate brownie.", 129, 1, 1),
    ("Vanilla Ice Cream", "Desserts", "Two scoops of vanilla ice cream.", 89, 1, 1),
    ("Masala Chai", "Drinks", "Indian tea brewed with warming spices.", 49, 1, 1),
    ("Fresh Lime Soda", "Drinks", "Fresh lime with soda, sweet or salted.", 69, 1, 1),
    ("Mango Lassi", "Drinks", "Yogurt drink blended with mango.", 99, 1, 1),
]

FAQS = [
    ("Do you have vegetarian food?", "Yes. Our menu includes vegetarian pizzas, burgers, pasta, Indian food, desserts, and drinks."),
    ("Is delivery available?", "Yes, Foodie Corner offers delivery."),
    ("What payment methods do you accept?", "We accept cash, UPI, and credit or debit cards."),
    ("Can I make a reservation?", "Please call Foodie Corner directly for reservation information."),
    ("Do you have non-vegetarian food?", "Yes. Our menu includes chicken pizza, a chicken burger, chicken pasta, and chicken biryani."),
]


def initialize_database(
    database_path: Optional[Union[str, Path]] = None
) -> Path:
    """Create tables and insert the seed records only if they are missing."""
    path = Path(database_path) if database_path else DATABASE_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(str(path)) as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS menu (
                item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_name TEXT NOT NULL UNIQUE,
                category TEXT NOT NULL,
                description TEXT NOT NULL,
                price REAL NOT NULL CHECK (price >= 0),
                is_vegetarian INTEGER NOT NULL CHECK (is_vegetarian IN (0, 1)),
                is_available INTEGER NOT NULL DEFAULT 1 CHECK (is_available IN (0, 1))
            );
            CREATE TABLE IF NOT EXISTS restaurant_info (
                restaurant_name TEXT PRIMARY KEY,
                address TEXT NOT NULL,
                phone TEXT NOT NULL,
                opening_time TEXT NOT NULL,
                closing_time TEXT NOT NULL,
                delivery_available INTEGER NOT NULL CHECK (delivery_available IN (0, 1)),
                accepted_payment_methods TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS faq (
                question TEXT PRIMARY KEY,
                answer TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS chat_history (
                exchange_id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                customer_message TEXT NOT NULL,
                bot_response TEXT NOT NULL,
                timestamp TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        connection.executemany(
            "INSERT OR IGNORE INTO menu "
            "(item_name, category, description, price, is_vegetarian, is_available) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            MENU_ITEMS,
        )
        connection.execute(
            "INSERT OR IGNORE INTO restaurant_info "
            "(restaurant_name, address, phone, opening_time, closing_time, "
            "delivery_available, accepted_payment_methods) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                "Foodie Corner",
                "42 MG Road, Indiranagar, Bengaluru, Karnataka 560038",
                "+91 80 4567 8901",
                "11:00 AM",
                "10:30 PM",
                1,
                "Cash, UPI, and credit or debit cards",
            ),
        )
        connection.executemany(
            "INSERT OR IGNORE INTO faq (question, answer) VALUES (?, ?)", FAQS
        )
    return path


if __name__ == "__main__":
    try:
        created_path = initialize_database()
    except sqlite3.Error as error:
        raise SystemExit("Database setup failed: " + str(error))
    print("Foodie Corner database is ready at " + str(created_path))

