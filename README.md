# HELPU

HELPU is an AI-assisted workspace for interview preparation, meeting support, coding help, and private document context.

## Current release candidate

The repository now contains a deployable FastAPI application with:
- Email/password registration and login; signed bearer tokens; PBKDF2 password hashing.
- User-scoped session creation, listing, and deletion.
- User-scoped PDF, DOCX, TXT, and Markdown extraction and document storage.
- OpenAI-compatible chat completion integration for interview, meeting, coding, document, and general modes.
- A compact responsive web shell served at `/`.
- Docker and Render deployment configuration.

This is an early release candidate, **not the complete V4.0 commercial product**. Real-time audio capture/transcription, Windows desktop packaging, screen intelligence, embeddings/RAG, billing, email verification, password reset, admin console, and full analytics are not implemented yet. Do not advertise those as available.

## Local run

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Set a unique JWT_SECRET and optional OPENAI_API_KEY in .env
uvicorn helpu:app --reload
```

Open http://localhost:8000. API docs: http://localhost:8000/docs.

## Environment

- `JWT_SECRET`: required in production; use a long random secret.
- `DATABASE_URL`: SQLAlchemy URL. SQLite is suitable for local evaluation. Use managed PostgreSQL for production persistence.
- `OPENAI_API_KEY`: required to enable AI generation; never put this in browser code or commit it.
- `OPENAI_MODEL`: defaults to `gpt-4o-mini`.
- `OPENAI_BASE_URL`: defaults to OpenAI's API base URL.
- `CORS_ORIGINS`: comma-separated allowed origins.

## Free beta deployment

Live beta: https://helpu-ksa1.onrender.com

The Render free web service is deployed and its `/health` endpoint has returned HTTP 200 in Render logs. This beta uses isolated SQLite because the workspace already has its single active free PostgreSQL database assigned to another project; HELPU does not share that database. Render free-service filesystems are ephemeral, so user accounts, sessions, and uploaded documents may be lost after a restart or redeploy. Do not use this deployment for important user data. AI generation is not active until `OPENAI_API_KEY` is added privately in the Render service Environment settings.

## Deploy on Render

The root `render.yaml` and `Dockerfile` prepare a Docker web service. Before production use, configure a managed PostgreSQL `DATABASE_URL`, a generated `JWT_SECRET`, and `OPENAI_API_KEY`. Review the Render Blueprint plan before applying it. The free web-service filesystem is ephemeral; do not rely on SQLite there for durable user data.

## Privacy and safety

- Uploaded files are text-extracted and stored in the configured database, scoped to the owning user.
- Audio and screen capture are not implemented; HELPU does not silently record or capture.
- Do not upload sensitive material unless your deployment's privacy, retention, and security controls meet your requirements.
- Use HTTPS in production and configure backups, retention, monitoring, and rate limits before public launch.

## Status

See `docs/PROJECT_STATUS.md`, `docs/FEATURE_MATRIX.md`, and `docs/QA_TRACKER.md` for the current implementation and verification state.
