
# 1. Start with Python
FROM python:3.11-slim

# 2. Set the working directory inside the container
WORKDIR /app

# 3. Copy dependency list
COPY requirements.txt .

# 4. Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# 5. Copy the project into the container
COPY . .

# 6. Create a folder for the database
RUN mkdir -p /app/database

# 7. Make Streamlit's port available
EXPOSE 8501

# 8. Initialise database and start chatbot
CMD ["sh", "-c", "python setup_database.py && streamlit run frontend/chat.py --server.address=0.0.0.0 --server.port=8501"]
