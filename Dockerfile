FROM python:3.13-slim-bookworm@sha256:e7eb637a371cde6969075753238611dfda78dc9eeea4b5790708ebf4f1addee7 AS base

FROM base AS builder
WORKDIR /app
ENV POETRY_VIRTUALENVS_IN_PROJECT=true \
    POETRY_INSTALLER_RE_RESOLVE=false \
    POETRY_NO_INTERACTION=1
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY pyproject.toml poetry.lock ./
RUN poetry install --only main --no-root
COPY README.md LICENSE ./
COPY sillycation/ sillycation/
RUN poetry build --format wheel \
    && .venv/bin/python -m pip install --no-index --no-deps dist/*.whl \
    && .venv/bin/python -m pip check

FROM base AS runtime
RUN groupadd --gid 10001 sillycation \
    && useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin sillycation \
    && install -d -o 10001 -g 10001 -m 0750 /data
WORKDIR /app
COPY --from=builder /app/.venv /app/.venv
ENV PATH="/app/.venv/bin:${PATH}" PYTHONDONTWRITEBYTECODE=1
USER 10001:10001
EXPOSE 8000
CMD ["uvicorn", "sillycation.adapters.api.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--no-proxy-headers"]
