# syntax=docker/dockerfile:1
# BRACE API image: multi-stage, non-root, CPU only, WITHOUT the `ingest` extra (no AGPL PyMuPDF,
# no Tesseract in prod). Build from the repo root: docker build -f apps/api/Dockerfile .
# Runs with a read-only root filesystem (deploy/docker-compose.prod.yml): it writes only to
# /home/app/.cache (model weights) and /app/var (SQLite), both volumes, and /tmp (tmpfs).
# arm64 (Oracle A1): docker buildx build --platform linux/arm64 -f apps/api/Dockerfile .

FROM python:3.12.13-slim-trixie AS builder
COPY --from=ghcr.io/astral-sh/uv:0.11.30 /uv /uvx /bin/
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/app/.venv
WORKDIR /app

# 1) Third-party deps only (cached layer): uv needs every workspace member's pyproject to read the lock.
COPY pyproject.toml uv.lock .python-version ./
COPY apps/api/pyproject.toml apps/api/pyproject.toml
COPY packages/engine/pyproject.toml packages/engine/pyproject.toml
COPY packages/rag/pyproject.toml packages/rag/pyproject.toml
COPY packages/evals/pyproject.toml packages/evals/pyproject.toml
COPY packages/cli/pyproject.toml packages/cli/pyproject.toml
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --package brace-api --no-install-workspace

# 2) Our code, installed non-editable.
COPY apps/api apps/api
COPY packages packages
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --package brace-api --no-editable

FROM python:3.12.13-slim-trixie AS runtime
RUN groupadd --system --gid 10001 app && \
    useradd --system --uid 10001 --gid app --create-home --home-dir /home/app app && \
    mkdir -p /home/app/.cache /app/var && chown app:app /home/app/.cache /app/var
WORKDIR /app
COPY --from=builder --chown=app:app /app/.venv /app/.venv
COPY --chown=app:app config /app/config
COPY --chown=app:app rules /app/rules
COPY --chown=app:app data/manifest.yaml /app/data/manifest.yaml
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    API_HOST=0.0.0.0 \
    API_PORT=8000 \
    HF_HOME=/home/app/.cache/huggingface
USER app
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=4s --start-period=20s --retries=5 \
    CMD ["python", "-c", "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/readyz', timeout=3).status == 200 else 1)"]
# --no-access-log: uvicorn's access log would print query strings (possible PII).
CMD ["uvicorn", "--factory", "brace_api.main:create_app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
