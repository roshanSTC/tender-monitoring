# Use Microsoft's official Playwright Python image with Chromium pre-installed
FROM mcr.microsoft.com/playwright/python:v1.65.2-jammy

# Set working directory
WORKDIR /app

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    DEBIAN_FRONTEND=noninteractive

# Copy dependency definition
COPY requirements.txt .

# Install python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy application source code
COPY . .

# Run tender monitoring main process
CMD ["python", "main.py"]
