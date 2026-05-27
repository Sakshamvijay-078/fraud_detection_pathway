FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    librdkafka-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project files
COPY . .

# Create required directories
RUN mkdir -p \
    /app/data/transactions \
    /app/data/user_data \
    /app/data/merchant_data \
    /app/output/enriched_stream \
    /app/output/logs

# Expose monitoring port
EXPOSE 8080

# Default command (can be overridden)
CMD ["python", "part1_stream_ingestion/pipeline/ingestion_pipeline.py"]
