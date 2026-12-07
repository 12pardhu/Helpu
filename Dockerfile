FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY helpu.py .
COPY helpu_services ./helpu_services
COPY migrations ./migrations
COPY alembic.ini .
EXPOSE 8000
CMD ["sh","-c","alembic upgrade head && uvicorn helpu:app --host 0.0.0.0 --port ${PORT:-8000}"]
