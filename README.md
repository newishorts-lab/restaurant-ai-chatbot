# Foodie Corner Restaurant Chatbot

Foodie Corner is a small restaurant assistant you can run on your own computer.
It can look up menu items, prices, dietary choices, opening hours, address,
delivery, payment methods, and simple FAQs. Its menu facts come from SQLite.
When Ollama is installed, a local AI model can rank suitable menu suggestions.
No paid API or cloud AI service is used.

> **About this computer:** it was identified as an Intel MacBookPro11,4 with
> macOS 12.7.6 and 16 GB of RAM. This is more memory than the 8 GB target, but
> the older Intel CPU will run a language model on the CPU and may be slow.
> Ollama was not installed during project setup. The project is configured for
> `qwen2.5:1.5b`, a small model option (the Ollama tag uses a quantized model).
> Before installing Ollama, check the current [official Ollama for macOS
> download page](https://ollama.com/download/mac) for operating-system support.
> If its current installer does not support Monterey, do not force an
> unsupported install or switch to a paid cloud API. The SQLite-powered menu
> and restaurant answers will still work; AI-ranked suggestions will clearly
> say that they are using a basic database fallback.

## What the parts do

Think of the app like a restaurant:

- **Streamlit** is the dining room customers see: the chat, menu, and buttons.
- **The Python backend** is the staff: it understands a request and chooses the
  right database lookup.
- **SQLite** is the restaurant's notebook. It is the source of truth for menu
  items, prices, restaurant details, FAQs, and saved chat exchanges.
- **Ollama** is an optional local helper. It can choose among dishes that SQL
  already checked. It cannot add a dish or price to the database.

### Folder map

```text
restaurant-chatbot/
├── frontend/
│   └── chat.py             # Streamlit pages, chat bubbles, sidebar, menu
├── backend/
│   ├── chatbot.py          # Routes questions and builds verified answers
│   ├── database.py         # Safe SQLite reads and chat-history writes
│   ├── ai_engine.py        # Calls the local Ollama HTTP API
│   ├── prompts.py          # Rules given to the local model
│   └── validator.py        # Checks model selections and displayed menu facts
├── database/
│   └── restaurant.db       # Created by setup_database.py
├── config/
│   └── settings.py         # Database path and local model settings
├── tests/
│   └── test_app.py         # Offline checks; no Ollama is needed to run tests
├── setup_database.py       # Makes tables and inserts sample data once
├── requirements.txt        # Python packages used by the app
└── README.md
```

`tests/` is an extra folder so the important behavior can be checked without
starting the web page or connecting to an AI service.

## How one chat message travels

1. A customer types into `frontend/chat.py`.
2. `backend/chatbot.py` checks whether it is an hours, address, menu, budget,
   or recommendation question.
3. `backend/database.py` uses parameterized SQL to read matching records.
   Prices, diet labels, and availability are filtered by SQLite—not guessed by
   the AI.
4. For a recommendation, `backend/ai_engine.py` sends the verified candidate
   dish IDs and recent chat context to Ollama on this computer.
5. `backend/validator.py` rejects IDs outside the SQL results. The displayed
   names and prices are then copied from those verified database rows.
6. The answer appears in Streamlit and the exchange is saved in `chat_history`.

The validator catches unsupported IDs, known unapproved dish names, and
unapproved rupee amounts. No language model can be promised perfectly
accurate; restaurant facts are therefore returned from SQLite whenever
possible, and AI output is restricted to selecting from verified candidates.

## Database notes

`setup_database.py` creates four tables:

- `menu` stores the dish name, category, description, rupee price, vegetarian
  flag, and availability.
- `restaurant_info` stores Foodie Corner's address, phone, hours, delivery,
  and payment methods.
- `faq` stores common questions and their approved answers.
- `chat_history` stores each customer message, answer, conversation ID, and
  timestamp.

The setup uses unique keys and `INSERT OR IGNORE`. You can run it more than
once without getting duplicate sample dishes or FAQs. The sample address and
contact details are fictional.

## Install and run

Open the `restaurant-chatbot` folder in VS Code. In VS Code's Terminal, run
these commands from that folder. Each command is shown separately so you can
see whether it succeeds.

### 1. Make a private Python environment

```bash
python3 -m venv .venv
```

This makes a project-only place for packages, so they do not change other
Python projects on your Mac.

### 2. Install the two Python packages

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
```

`streamlit` draws the web app. `requests` lets Python speak to Ollama over the
local computer network interface.

### 3. Create the database

```bash
python setup_database.py
```

You should see a message saying where `database/restaurant.db` was created.
Running the command again is safe.

### 4. Start the website

```bash
streamlit run frontend/chat.py
```

Streamlit prints a local address, usually `http://localhost:8501`. Open it in
your browser. Stop the app with **Control+C** in the terminal.

## Optional: connect local AI with Ollama

The application never contacts a paid AI API. It uses Ollama's local service at
`http://127.0.0.1:11434`.

1. Check the [official Ollama macOS download page](https://ollama.com/download/mac)
   and confirm that the installer supports your macOS release.
2. Install Ollama only if your system is supported, then start the Ollama app.
3. In a terminal, download the configured model:

   ```bash
   ollama pull qwen2.5:1.5b
   ```

4. Confirm it is available:

   ```bash
   ollama list
   ```

5. Restart or refresh the chatbot. The sidebar reports whether the local model
   is ready.

If Ollama will not install on macOS Monterey, keep using menu and restaurant
lookups without AI. For AI suggestions, use a computer and operating system
supported by Ollama. Do not enter a cloud API key or use an `:cloud` model.

To select another locally installed Ollama model, set `OLLAMA_MODEL` before
starting Streamlit. The default is `qwen2.5:1.5b`. You can also set
`OLLAMA_URL` if the local service is listening on another address.

## Common problems

| What you see | What to do |
|---|---|
| `python3` is not found | Install Python 3 from [python.org](https://www.python.org/downloads/) and reopen the terminal. The project dependencies are pinned for Python 3.9 or newer. |
| `streamlit: command not found` | Activate the environment with `source .venv/bin/activate`, then repeat `python -m pip install -r requirements.txt`. |
| The page says the database is missing | From this project folder, activate `.venv` and run `python setup_database.py`. |
| Ollama is not connected | Start the Ollama app. The menu still works while it is off; AI suggestions will explicitly use basic SQL matches. |
| The model is missing | Run `ollama pull qwen2.5:1.5b`, then refresh the page. |
| Ollama installer refuses this Mac | Monterey may not be supported by the current installer. Do not force it; use the database features or a supported computer. |
| The model is slow | This Intel Mac runs the model on its CPU. A smaller local model may be faster, or use the SQL-only answers while Ollama is stopped. |
| Port 8501 is already in use | Run `streamlit run frontend/chat.py --server.port 8502` and open the address Streamlit prints. |

## Tests

The automated tests use temporary SQLite databases and do not require Ollama:

```bash
python -m unittest discover -s tests -v
```

The script checks repeatable database setup, SQL filters, restaurant lookup,
hours, vegetarian menu answers, follow-up memory, empty and unrelated
questions, the Ollama-offline fallback, and fact validation.

### Manual question plan (30 examples)

Try these in the chat after starting the app:

1. What pizzas do you have?
2. Show me vegetarian pizzas.
3. Do you have non-vegetarian pizzas?
4. What is the price of Margherita Pizza?
5. How much does a Chicken Burger cost?
6. List your burgers.
7. Which pasta dishes are vegetarian?
8. Show me Indian food.
9. Do you have desserts?
10. What drinks are available?
11. What vegetarian food do you have?
12. What non-vegetarian food do you have?
13. Suggest food under ₹250.
14. What can I get for ₹100?
15. Recommend a vegetarian pizza under ₹300.
16. Suggest a non-vegetarian Indian meal below ₹350.
17. Which Indian dish is cheapest?
18. What time do you open?
19. When do you close?
20. What is your address?
21. Where are you located?
22. What is your phone number?
23. Do you deliver?
24. Which payment methods do you accept?
25. Do you have vegetarian food? (FAQ)
26. Show me vegetarian pizzas. *(then ask)* Which is the cheapest?
27. What can I get for ₹300? *(then ask)* Which one is vegetarian?
28. Is a gluten-free menu available?
29. How do I repair a bicycle?
30. *(send an empty message)* Confirm the app asks for a question without crashing.

The gluten-free question should not cause the assistant to invent a policy.
The bicycle question should receive a polite restaurant-scope reminder.
For unknown details, ask the restaurant directly using the displayed phone
number.

## Privacy and limitations

Ollama runs on the computer when installed. The app does not send chat messages
to a cloud model. The SQLite database retains chat exchanges locally;
clearing the on-screen chat starts a fresh conversation but does not erase
those saved records. This is a learning project, not an ordering system:
messages do not place orders or confirm reservations.
