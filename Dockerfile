FROM python:3.12-slim

WORKDIR /app

# Install packages first so Docker can cache this layer
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir --default-timeout=120 --retries 10 -r backend/requirements.txt

# Copy the app code
COPY backend backend
COPY frontend frontend

WORKDIR /app/backend
EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
