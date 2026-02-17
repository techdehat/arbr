FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt pytest

COPY . .
RUN pip install --no-cache-dir -e .

# Default: run tests then demo
CMD ["sh", "-c", "echo '=== Running Unit Tests ===' && pytest tests/ -v && echo '' && echo '=== Running Pricing Agent Demo ===' && python examples/pricing_agent/demo.py"]
