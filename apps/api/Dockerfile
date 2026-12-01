FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN groupadd --system mool && useradd --system --gid mool --create-home mool \
    && pip install --no-cache-dir uv

COPY pyproject.toml uv.lock* ./
RUN uv sync --frozen --no-dev || uv sync --no-dev

COPY src ./src
RUN chown -R mool:mool /app

USER mool

EXPOSE 8000

CMD ["uv", "run", "--no-sync", "uvicorn", "mool_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
