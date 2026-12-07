FROM node:22-alpine AS web-build
WORKDIR /web
COPY apps/web/package*.json ./
RUN npm install
COPY apps/web ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 AUTO_CREATE_TABLES=false
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY helpu.py .
COPY helpu_services ./helpu_services
COPY migrations ./migrations
COPY alembic.ini .
COPY --from=web-build /web/dist ./web_dist
EXPOSE 8000
CMD ["sh","-c","alembic upgrade head && uvicorn helpu:app --host 0.0.0.0 --port ${PORT:-8000}"]
