FROM python:3.11-slim

# Dedicated verifier image: the agent never sees tests/ or the expected answers.
RUN pip install --no-cache-dir pytest==8.3.3

WORKDIR /app

COPY . /tests/
