FROM python:3.11.4-slim AS base

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    && rm -rf /var/lib/apt/lists/*

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements/prod.txt .
RUN pip install --no-cache-dir -r prod.txt

WORKDIR /app

ENV CONFIG=./config/local.yaml

EXPOSE 8080

FROM base as prod

COPY bot bot
COPY config config

FROM prod AS dev

ENV PYTHONUNBUFFERED 1
ENV PYTHONDONTWRITEBYTECODE 1
COPY requirements/*.txt ./
RUN pip install --no-cache-dir -r tools.txt
