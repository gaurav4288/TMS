# -------------------------------
# Base image
# -------------------------------
FROM python:3.11

# -------------------------------
# Environment settings
# -------------------------------
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# -------------------------------
# System dependencies (minimal for opencv-python-headless)
# -------------------------------
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    git \
    poppler-utils \
    tesseract-ocr \
    libglib2.0-0 \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# -------------------------------
# Working directory
# -------------------------------
WORKDIR /app

# -------------------------------
# Install Python dependencies
# -------------------------------
COPY requirements.txt /app/
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# -------------------------------
# Copy project
# -------------------------------
COPY . /app/

# -------------------------------
# Django settings
# -------------------------------
ENV DJANGO_SETTINGS_MODULE=aluabot.settings
ENV PYTHONPATH=/app

# -------------------------------
# Expose Django port
# -------------------------------
EXPOSE 8000

# -------------------------------
# Default command
# -------------------------------
CMD ["sh", "-c", "python manage.py migrate && python manage.py runserver 0.0.0.0:8000"]
