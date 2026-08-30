FROM python:3.11-slim

WORKDIR /app

# System deps for pyttsx3 (offline TTS fallback) - optional, safe to skip if unavailable.
RUN apt-get update && apt-get install -y --no-install-recommends \
    espeak-ng \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8501

# App runs entirely in Demo Mode if no .env / API keys are provided.
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
