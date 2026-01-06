FROM python:3.10-slim

# Install system dependencies for Playwright
RUN apt-get update && apt-get install -y \\
    wget \\
    gnupg \\
    ca-certificates \\
    fonts-liberation \\
    libasound2 \\
    libatk-bridge2.0-0 \\
    libatk1.0-0 \\
    libatspi2.0-0 \\
    libcups2 \\
    libdbus-1-3 \\
    libdrm2 \\
    libgbm1 \\
    libgtk-3-0 \\
    libnspr4 \\
    libnss3 \\
    libwayland-client0 \\
    libxcomposite1 \\
    libxdamage1 \\
    libxfixes3 \\
    libxkbcommon0 \\
    libxrandr2 \\
    xdg-utils \\
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install Playwright browsers
RUN playwright install chromium
RUN playwright install-deps

# Copy application code
COPY . .

# Create data directory
RUN mkdir -p /app/data

# Expose port
EXPOSE 8000

# Run the application
CMD ["python", "-m", "src.api.main"]