FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py .
COPY call_of_coding_bot ./call_of_coding_bot
COPY assets ./assets

RUN useradd --create-home --uid 10001 botuser \
    && mkdir -p /app/data \
    && chown -R botuser:botuser /app

USER botuser

# Mount a persistent volume at /app/data so sessions survive redeploys.
VOLUME ["/app/data"]

CMD ["python", "main.py"]
