"""Streamlit chat screen and menu browser."""

import sys
import sqlite3
from pathlib import Path
from uuid import uuid4

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend import ai_engine, chatbot, database

from setup_database import initialize_database

initialize_database()

st.set_page_config(
    page_title="Foodie Corner",
    page_icon="FC",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@700;800&display=swap');

    html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
    .stApp { background: #F7F5F0; color: #201F1D; }
    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stToolbar"] { display: none; }
    [data-testid="stSidebar"] {
        background: #20201E;
        border-right: 1px solid #343431;
        padding: 1.25rem 1.15rem;
    }
    [data-testid="stSidebar"] * { color: #F7F5F0; }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color: #BEBDB6; }
    [data-testid="stSidebar"] hr { border-color: #3A3A36; }

    .brand { display: flex; align-items: center; gap: 12px; margin-bottom: 1.7rem; }
    .brand-mark {
        width: 44px; height: 44px; border-radius: 50%;
        display: grid; place-items: center;
        background: #E85D3F; color: white; font: 800 16px 'Manrope', sans-serif;
        letter-spacing: -1px;
    }
    .brand-name { font: 800 19px 'Manrope', sans-serif; color: #fff; }
    .brand-tag { font-size: 12px; color: #9D9C95; margin-top: 2px; }

    .side-label {
        color: #85847E; font-size: 11px; font-weight: 700;
        letter-spacing: 1.2px; text-transform: uppercase; margin: 0 0 10px;
    }
    .side-info { display: grid; gap: 10px; }
    .side-row { display: flex; gap: 9px; align-items: flex-start; font-size: 13px; line-height: 1.45; }
    .side-row .icon { color: #E85D3F; min-width: 17px; }

    .hero {
        display: flex; justify-content: space-between; align-items: flex-end;
        padding: 3.2rem 0 1.35rem;
        border-bottom: 1px solid #DEDDD7;
    }
    .hero h1 { font: 800 38px/1.08 'Manrope', sans-serif; letter-spacing: -1.8px; margin: 0 0 8px; color: #201F1D; }
    .hero p { margin: 0; color: #77766F; font-size: 15px; }
    .status-chip { display: inline-flex; align-items: center; gap: 7px; border: 1px solid #DEDDD7; background: #fff; padding: 8px 12px; border-radius: 999px; font-size: 12px; color: #65655F; }
    .status-dot { width: 7px; height: 7px; border-radius: 50%; background: #70A36B; }

    [data-testid="stTabs"] { margin-top: 8px; }
    [data-testid="stTabs"] button { color: #77766F; border: none; padding: 14px 18px; }
    [data-testid="stTabs"] button[aria-selected="true"] { color: #201F1D; border-bottom: 2px solid #E85D3F; }

    [data-testid="stChatMessage"] {
        border: 1px solid #E3E1DA; border-radius: 18px;
        padding: 0.75rem 1rem; margin: 0.6rem 0; max-width: 82%;
        background: #FFFFFF; box-shadow: 0 3px 14px rgba(31,30,27,.025);
        color: #252421 !important;
    }
    [data-testid="stChatMessage"] [data-testid="stMarkdownContainer"],
    [data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] * {
        color: #252421 !important;
    }
    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
        margin-left: auto; background: #FFE8DF; border-color: #F4CABA;
        flex-direction: row-reverse;
    }
    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]) { margin-right: auto; }
    [data-testid="stTextInput"] input {
        background: #FFFFFF !important; color: #252421 !important;
        border: 1px solid #DAD8D1 !important; border-radius: 12px !important;
    }
    [data-testid="stTextInput"] input::placeholder { color: #77766F !important; opacity: 1; }

    .welcome-card { background: #ECE9DF; border-radius: 18px; padding: 22px 24px; margin: 20px 0 10px; }
    .welcome-card h3 { font: 800 20px 'Manrope', sans-serif; margin: 0 0 5px; }
    .welcome-card p { margin: 0; color: #77766F; font-size: 14px; }

    div.stButton > button {
        border-radius: 10px; border: 1px solid #DDDBD3;
        background: #FFFFFF; color: #45443F; min-height: 42px;
        font-weight: 600; box-shadow: none;
    }
    div.stButton > button:hover { border-color: #E85D3F; color: #E85D3F; background: #FFF8F5; }
    [data-testid="stFormSubmitButton"] button {
        background: #E85D3F !important; color: #FFFFFF !important;
        border-color: #E85D3F !important; min-height: 42px;
    }
    [data-testid="stFormSubmitButton"] button:hover {
        background: #D94C31 !important; color: #FFFFFF !important;
        border-color: #D94C31 !important;
    }

    [data-testid="stSidebar"] div.stButton > button {
        background: transparent; color: #D7D6D0; border-color: #45453F;
        border-radius: 9px;
    }
    [data-testid="stSidebar"] div.stButton > button:hover { color: #fff; border-color: #E85D3F; }

    .menu-toolbar { background: #fff; border: 1px solid #E3E1DA; border-radius: 16px; padding: 14px 16px 4px; margin: 12px 0 18px; }
    .menu-card { background: #fff; border: 1px solid #E5E3DC; border-radius: 16px; padding: 18px 18px 16px; min-height: 210px; margin-bottom: 14px; }
    .dish-top { display: flex; justify-content: space-between; align-items: start; gap: 8px; }
    .dish-name { font: 800 17px/1.25 'Manrope', sans-serif; color: #252421; max-width: 72%; }
    .dish-price { color: #E85D3F; font: 800 17px 'Manrope', sans-serif; white-space: nowrap; }
    .dish-meta { display: flex; align-items: center; gap: 7px; margin: 9px 0 12px; color: #85847E; font-size: 12px; }
    .diet-dot { width: 8px; height: 8px; border-radius: 50%; background: #70A36B; }
    .diet-dot.nonveg { background: #D45B48; }
    .dish-description { color: #77766F; font-size: 13px; line-height: 1.55; min-height: 62px; }
    .category-pill { display: inline-flex; padding: 5px 8px; border-radius: 6px; background: #F1EFE8; color: #77766F; font-size: 11px; }

    @media (max-width: 700px) {
        .hero { padding-top: 1.2rem; }
        .hero h1 { font-size: 30px; }
        .status-chip { display: none; }
        [data-testid="stChatMessage"] { max-width: 94%; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

@st.cache_data(ttl=30)
def get_groq_status():
    return ai_engine.check_groq()


if "messages" not in st.session_state:
    st.session_state.messages = []
if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = str(uuid4())

with st.sidebar:
    st.markdown("""
        <div class="brand">
            <div class="brand-mark">FC</div>
            <div>
                <div class="brand-name">Foodie Corner</div>
                <div class="brand-tag">Neighbourhood kitchen</div>
            </div>
        </div>
    """, unsafe_allow_html=True)

    try:
        restaurant = database.get_restaurant_info()
        st.markdown('<p class="side-label">Visit us</p>', unsafe_allow_html=True)
        st.markdown(f"""
            <div class="side-info">
                <div class="side-row"><span class="icon">◆</span><span>{restaurant['address']}</span></div>
                <div class="side-row"><span class="icon">⌁</span><span>{restaurant['phone']}</span></div>
                <div class="side-row"><span class="icon">◷</span><span>{restaurant['opening_time']} – {restaurant['closing_time']}</span></div>
                <div class="side-row"><span class="icon">↗</span><span>{'Delivery available' if restaurant['delivery_available'] else 'Delivery unavailable'}</span></div>
            </div>
        """, unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown('<p class="side-label">Payments</p>', unsafe_allow_html=True)
        st.caption(restaurant["accepted_payment_methods"])
    except sqlite3.Error as error:
        st.error("Restaurant details could not be loaded: " + str(error))

    st.markdown("<hr>", unsafe_allow_html=True)
    st.markdown('<p class="side-label">Assistant status</p>', unsafe_allow_html=True)
    groq_status = get_groq_status()

    if groq_status["model_ready"]:
        st.caption("Groq AI is connected and ready")
    elif groq_status["available"]:
        st.caption("Groq connected, but configured model unavailable")
    else:
        st.caption("Using verified SQLite answers")

    if st.button("Clear conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.conversation_id = str(uuid4())
        st.rerun()

st.markdown("""
    <div class="hero">
        <div>
            <h1>What are you craving?</h1>
            <p>Ask for a dish, a budget, or simply a good idea.</p>
        </div>
        <div class="status-chip"><span class="status-dot"></span> Menu available</div>
    </div>
""", unsafe_allow_html=True)

chat_tab, menu_tab = st.tabs(["Assistant", "Full menu"])

with chat_tab:
    if not st.session_state.messages:
        st.markdown("""
            <div class="welcome-card">
                <h3>How can I help?</h3>
                <p>I’ll find a match from our actual menu, not a guess.</p>
            </div>
        """, unsafe_allow_html=True)
        suggestions = [
            "Show me vegetarian pizzas",
            "What can I get under ₹250?",
            "Which Indian dish is cheapest?",
            "Are you open today?",
        ]
        suggestion_columns = st.columns(2)
        for index, suggestion in enumerate(suggestions):
            if suggestion_columns[index % 2].button(
                suggestion, key="suggestion_" + str(index), use_container_width=True
            ):
                st.session_state.pending_question = suggestion
                st.rerun()

    pending = st.session_state.pop("pending_question", None)
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    with st.form("chat_form", clear_on_submit=True):
        input_column, send_column = st.columns([6, 1])
        with input_column:
            typed = st.text_input(
                "Message",
                placeholder="Ask about the menu or restaurant…",
                label_visibility="collapsed",
            )
        with send_column:
            submitted = st.form_submit_button("Send", use_container_width=True)

    prompt = (typed.strip() if submitted else None) or pending
    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.spinner("Checking today’s menu…"):
            answer = chatbot.respond(
                prompt,
                history=st.session_state.messages[:-1],
                conversation_id=st.session_state.conversation_id,
            )
        st.session_state.messages.append({"role": "assistant", "content": answer})
        st.rerun()

with menu_tab:
    try:
        all_items = database.get_menu()
        categories = ["All dishes"] + sorted({item["category"] for item in all_items})

        st.markdown('<div class="menu-toolbar">', unsafe_allow_html=True)
        filter_columns = st.columns(3)
        selected_category = filter_columns[0].selectbox("Category", categories)
        dietary_choice = filter_columns[1].selectbox(
            "Diet", ["All", "Vegetarian", "Non-vegetarian"]
        )
        max_price = filter_columns[2].number_input(
            "Maximum price (₹)", min_value=0, value=1000, step=50
        )
        st.markdown("</div>", unsafe_allow_html=True)

        filtered_items = database.get_menu(
            category=None if selected_category == "All dishes" else selected_category,
            vegetarian_only=True if dietary_choice == "Vegetarian" else None,
            non_vegetarian_only=dietary_choice == "Non-vegetarian",
            max_price=max_price if max_price > 0 else None,
        )
        if not filtered_items:
            st.info("No dishes match those filters.")
        else:
            cards = st.columns(3)
            for index, item in enumerate(filtered_items):
                with cards[index % 3]:
                    vegetarian = bool(item["is_vegetarian"])
                    st.markdown(f"""
                        <div class="menu-card">
                            <div class="dish-top">
                                <div class="dish-name">{item['item_name']}</div>
                                <div class="dish-price">₹{float(item['price']):.0f}</div>
                            </div>
                            <div class="dish-meta">
                                <span class="diet-dot {'nonveg' if not vegetarian else ''}"></span>
                                <span>{'Vegetarian' if vegetarian else 'Non-vegetarian'}</span>
                                <span>·</span>
                                <span>{item['category']}</span>
                            </div>
                            <div class="dish-description">{item['description']}</div>
                        </div>
                    """, unsafe_allow_html=True)
    except sqlite3.Error as error:
        st.error("The menu could not be loaded: " + str(error))
