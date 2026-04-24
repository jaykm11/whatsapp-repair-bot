FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/
COPY professionals.json .

ENV PYTHONPATH=/app

# Cloud Run injects PORT=8080; fall back to 8080 if not set
CMD exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080}
