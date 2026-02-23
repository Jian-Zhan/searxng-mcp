FROM python:3.11-slim

WORKDIR /app

# Copy project files
COPY pyproject.toml README.md ./
COPY src/ src/

# Install dependencies
RUN pip install --no-cache-dir .

EXPOSE 3000

CMD ["python", "-m", "searxng_mcp"]
