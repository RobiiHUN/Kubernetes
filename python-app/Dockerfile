FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_MODE=server \
    APP_VERSION=2.0

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN groupadd --gid 10001 appuser \
    && useradd --uid 10001 --gid appuser --no-create-home appuser

COPY --chown=appuser:appuser app.py load_generator.py entrypoint.py ./

USER appuser

EXPOSE 5000

CMD ["python", "entrypoint.py"]
