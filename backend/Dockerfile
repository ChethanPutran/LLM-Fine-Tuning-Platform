# syntax=docker/dockerfile:1
# Backend API / pipeline worker image. Dependencies come from uv.lock, so the
# image matches the local development environment. TORCH_EXTRA picks the PyTorch
# build: cpu (default, small) or cu (PyPI wheels with CUDA, several GB larger).
FROM python:3.12-slim

ARG TORCH_EXTRA=cpu

COPY --from=ghcr.io/astral-sh/uv:0.12 /uv /usr/local/bin/uv

WORKDIR /app
# RUNTIME_PATH holds all runtime output (data, models, logs, settings); mount a volume there.
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONPATH=/app/src \
    RUNTIME_PATH=/app/var

# Dependency layer first, so code changes do not reinstall packages. The cache
# mount keeps downloaded wheels between builds (it is not part of the image).
COPY pyproject.toml uv.lock .python-version README.md ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-project --extra "$TORCH_EXTRA"

COPY config ./config
COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --extra "$TORCH_EXTRA"

# The commit the image was built from, recorded as each run's code version (an image has no .git). Last, so a new
# commit does not invalidate the layers above. CI passes it: --build-arg BUILD_COMMIT=<sha>.
ARG BUILD_COMMIT=""
ENV PATH="/app/.venv/bin:$PATH" \
    BUILD_COMMIT=$BUILD_COMMIT
EXPOSE 8000
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
