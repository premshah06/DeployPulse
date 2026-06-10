FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libpq-dev curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Train anomaly model at build time if it doesn't exist
RUN if [ ! -f models/anomaly_model.onnx ]; then \
    python models/train_anomaly.py; \
    fi

ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

CMD ["uvicorn", "backend.api.main:socket_app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
