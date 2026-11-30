# Admin API — Python 3.15 + FastAPI (ADR-0005, ADR-0012)
# Build context must be repo root so packages/python/mintkey-models/ is accessible.
# Pinned 2026-11-22; re-pin every quarter.
# uv's documented pattern: the uv binary copied onto python:3.15-slim-bookworm, because the
# ghcr.io/astral-sh/uv:python3.12-bookworm-slim image still shipped Debian 12.13 (2026-10: perl-base, krb5,
# pcre2 HIGH/CRITICAL fixed only in later point releases). Both FROM lines are digest-pinned for Dependabot.
FROM ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f AS uv
FROM python:3.15-slim-bookworm@sha256:96599df822d0e1c6bb700014a05c7f3c8cabc6e0f7ff3c4f9f69cee033b4b5d9
COPY --from=uv /uv /uvx /usr/local/bin/
# The base image's pip vendors msgpack 1.1.2 / urllib3 2.7.0 / setuptools 70.3.0 (Trivy HIGH). Dependencies are
# installed by uv, so pip is not needed at runtime.
RUN rm -rf /usr/local/lib/python3.15/site-packages/pip /usr/local/lib/python3.15/site-packages/pip-*.dist-info /usr/local/bin/pip /usr/local/bin/pip3 /usr/local/bin/pip3.15

WORKDIR /app

# Copy lock + manifest first for layer cache
COPY apps/admin-api/pyproject.toml apps/admin-api/uv.lock ./
RUN uv sync --frozen --no-install-project --no-dev

# Copy source
COPY apps/admin-api/src/ src/
# Copy shared mintkey_models package directly into PYTHONPATH so no editable install needed.
COPY packages/python/mintkey-models/mintkey_models/ src/mintkey_models/

# Install the project itself (without re-resolving) — picks up admin_api package
RUN uv sync --frozen --no-dev

ENV PYTHONPATH=/app/src
ENV PORT=8080
ENV PATH="/app/.venv/bin:$PATH"

# Run as non-root (UID 65532 matches distroless nonroot convention for consistency)
RUN useradd -u 65532 -M -s /sbin/nologin nonroot && chown -R 65532:65532 /app
USER 65532:65532

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python3 -c "import urllib.request,sys; urllib.request.urlopen('http://localhost:8080/v1/health'); sys.exit(0)" || exit 1

CMD ["uvicorn", "admin_api.main:app", "--host", "0.0.0.0", "--port", "8080"]
