FROM python:3.11-slim

WORKDIR /app

# Install curl for healthcheck
RUN apt-get update && apt-get install -y --no-install-recommends curl \
  && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml ./
RUN pip install --no-cache-dir poetry \
  && poetry config virtualenvs.create false \
  && poetry install --no-interaction --no-ansi --no-dev

COPY . .
RUN poetry install --no-interaction --no-ansi

# Default: run API
EXPOSE 8000
CMD ["uvicorn", "clawbigbrother.main:app", "--host", "0.0.0.0", "--port", "8000"]
