
FROM python:3.11-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app \
    HF_HOME=/models/huggingface \
    TOKENIZERS_PARALLELISM=false \
    PIP_NO_CACHE_DIR=1

# System dependencies for PDF extraction and OCR
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    tesseract-ocr \
    tesseract-ocr-eng \
    poppler-utils \
    libgl1 \
    libglib2.0-0 \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .

RUN pip install --upgrade pip \
    && pip install -r requirements.txt

# Copy application
COPY . .

RUN mkdir -p /app/output /models/huggingface

EXPOSE 8000 8080 8501

CMD ["python", "-m", "uvicorn", \
     "app.api.main:app", \
     "--host", "0.0.0.0", \
     "--port", "8000"]
