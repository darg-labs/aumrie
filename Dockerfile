# syntax=docker/dockerfile:1.7

FROM python:3.12-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:0.7.12 /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app

COPY pyproject.toml README.md LICENSE NOTICE ./
COPY aumrie ./aumrie
COPY app ./app

RUN uv venv /app/.venv && \
    uv pip install --python /app/.venv/bin/python --no-cache ".[app]"

FROM python:3.12-slim AS runtime

RUN groupadd --system aumrie && \
    useradd --system --gid aumrie --home-dir /app --shell /usr/sbin/nologin aumrie && \
    mkdir -p /data && \
    chown aumrie:aumrie /data

WORKDIR /app

COPY --from=builder --chown=aumrie:aumrie /app/.venv /app/.venv
COPY --from=builder --chown=aumrie:aumrie /app/aumrie /app/aumrie
COPY --from=builder --chown=aumrie:aumrie /app/app /app/app
COPY --chown=aumrie:aumrie data/samples /app/data/samples

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    AUMRIE_DATA_DIR="/data"

USER aumrie

EXPOSE 5000

CMD ["flask", "--app", "app", "run", "--host", "127.0.0.1", "--port", "5000"]
