FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=config.settings

WORKDIR /app/backend
COPY pyproject.toml /app/pyproject.toml
COPY telix /app/telix
RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir "/app[web]" "gunicorn>=23,<24"

COPY backend/ /app/backend/
RUN addgroup --system app && adduser --system --ingroup app app \
    && mkdir -p /app/backend/staticfiles \
    && chown -R app:app /app

USER app
EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3"]
