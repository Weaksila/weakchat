FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY music_bot.py .
COPY config.py .
COPY logo.png .

# Create necessary directories
RUN mkdir -p downloads

EXPOSE 10000

# Run the bot
CMD ["python", "music_bot.py"]
