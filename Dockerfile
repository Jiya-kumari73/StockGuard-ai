# StockGuard AI - Production Docker Container
# Optimized for Cloud Deployment (Render, Railway, Fly.io, Google Cloud Run, AWS)
FROM python:3.11-slim

# Prevent Python from writing .pyc files and enable unbuffered logging
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DEBIAN_FRONTEND=noninteractive \
    PORT=8501 \
    DATABASE_PATH="/data/stockguard.db"

# Install essential system libraries required by OpenCV, PyTorch, and YOLO
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    libgl1 \
    libglib2.0-0 \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Create persistent data directory for SQLite database storage
RUN mkdir -p /data && chmod 777 /data

# Copy requirements and install CPU-optimized PyTorch and dependencies
COPY requirements.txt /app/
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir torch torchvision --index-url https://download.pytorch.org/whl/cpu && \
    pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY . /app/

# If an initial stockguard.db exists and /data is empty, seed it on container start
RUN chmod +x /app/app.py

# Expose standard port (overridable by $PORT in cloud environments)
EXPOSE 8501

# Healthcheck to verify public accessibility
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:${PORT}/_stcore/health || exit 1

# Launch Streamlit bound to 0.0.0.0 and dynamic cloud $PORT
CMD ["sh", "-c", "streamlit run app.py --server.port=${PORT:-8501} --server.address=0.0.0.0 --server.headless=true --server.enableCORS=false --server.enableXsrfProtection=true"]
