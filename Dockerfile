# Microsoft's official Playwright image: Chromium + system deps preinstalled.
# Pin the tag to match the playwright version pinned in pyproject.toml / uv.lock.
FROM mcr.microsoft.com/playwright/python:v1.61.0-noble

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8080 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/app/.venv

WORKDIR /app

# Install uv itself, then install the project strictly from uv.lock (--frozen
# refuses to re-resolve, so a build never silently drifts onto a newer
# dependency version the way plain `pip install .` did before). To bump
# dependency versions on purpose, run `uv lock --upgrade` locally, review the
# diff, commit the updated uv.lock, and redeploy.
RUN pip install --upgrade pip && pip install uv

COPY pyproject.toml uv.lock README.md ./
COPY src ./src

RUN uv sync --frozen --no-dev

# The base image already has chromium; no `playwright install` needed.

EXPOSE 8080

CMD ["sh", "-c", "uv run uvicorn airhost_mcp.server:app --host 0.0.0.0 --port ${PORT}"]
