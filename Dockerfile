FROM python:3.13-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_LINK_MODE=copy

RUN pip install --no-cache-dir uv==0.11.19
WORKDIR /app

COPY pyproject.toml uv.lock README.md LICENSE ./
RUN uv sync --no-dev --frozen --extra agent --no-install-project

COPY src ./src
COPY web ./web
COPY evals ./evals
COPY reports ./reports
COPY alembic.ini ./
COPY migrations ./migrations
RUN uv sync --no-dev --frozen --extra agent

RUN useradd --create-home --uid 10001 agentgov
USER agentgov

EXPOSE 8000
CMD ["uv", "run", "--no-sync", "uvicorn", "agentgov.main:app", "--host", "0.0.0.0", "--port", "8000"]
