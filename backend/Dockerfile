# Use a lightweight python image
FROM python:3.11-slim

# Set working directory inside the container
WORKDIR /app

# Copy dependency definition first to leverage Docker build cache
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the backend files
COPY . .

# Expose the default port (optional documentation, cloud platforms override this)
EXPOSE 8000

# Run uvicorn server, binding to $PORT (falls back to 8000 if not specified by the hosting platform)
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]
