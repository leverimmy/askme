ARG IMAGE_REGISTRY=docker.io
FROM ${IMAGE_REGISTRY}/library/node:22-bookworm-slim AS assets
WORKDIR /build
COPY package.json package-lock.json ./
RUN npm ci --ignore-scripts --no-fund --no-audit
COPY frontend frontend
RUN npm run build

FROM ghcr.io/astral-sh/uv:0.12.5 AS uv
FROM ${IMAGE_REGISTRY}/library/python:3.12-slim-bookworm
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_ENV=production \
    PATH="/app/.venv/bin:$PATH"
COPY --from=uv /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project --no-cache \
    && useradd --uid 10001 --create-home --shell /usr/sbin/nologin askme \
    && mkdir data staticfiles \
    && chown askme data staticfiles
COPY manage.py ./
COPY box box
COPY config config
COPY templates templates
COPY static/art static/art
COPY --from=assets /build/static/dist static/dist
USER askme
CMD ["sh", "config/start.sh"]
