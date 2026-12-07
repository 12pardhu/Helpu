# HELPU Architecture

## Current runtime topology
- Web/API process: FastAPI application in root helpu.py.
- Web client: React + TypeScript + Vite in apps/web; production bundle is copied into web_dist and served by FastAPI at / and /assets. A legacy HTML fallback remains for local API-only use.
- Desktop client: Electron main process + preload bridge + React/Vite renderer under apps/desktop.
- Persistence: SQLAlchemy. SQLite is the local default. PostgreSQL is supported through DATABASE_URL. Alembic initial migration runs before the production FastAPI process. The deployed free beta currently uses ephemeral SQLite.
- AI adapters: helpu_services/providers.py.
- Deterministic intelligence: helpu_services/intelligence.py (question classification, lexical chunking and conservative resume extraction).
- Embeddings/retrieval: helpu_services/embeddings.py and helpu_services/retrieval.py (OpenAI/Gemini vector generation and cosine ranking with lexical fallback; vectors are JSON in SQL rows, not pgvector).
- Deployment: Docker + Render Blueprint; GitHub Actions runs backend tests and desktop build.

## Authenticated API flow
1. User registers or logs in.
2. Password is PBKDF2-HMAC-SHA256 hashed with a random salt.
3. API issues a signed expiring HMAC bearer token.
4. Protected endpoints validate token and user ownership before reading or mutating account data.

## AI response flow
1. Client sends prompt, mode, style, optional session, document IDs and optional resume ID.
2. API loads only records owned by authenticated user.
3. Document content is split into overlapping chunks and ranked lexically.
4. Retrieved chunks and selected resume text are passed as untrusted evidence.
5. Provider adapter calls OpenAI-compatible, Anthropic or Gemini chat APIs.
6. Usage counts are stored when provider usage metadata is returned.
7. User and assistant messages are stored for the selected session.

## Audio flow
1. User explicitly chooses microphone or screen/window audio sharing.
2. Desktop renderer records audio-only MediaRecorder chunks.
3. Client authenticates to /api/v1/ws/transcription with its bearer token as the first WebSocket message.
4. Server forwards each chunk to configured OpenAI-compatible transcription API or Deepgram.
5. Transcript and question classification are returned; audio is not persisted by API.

## Screen analysis flow
1. User explicitly selects a screen/window through OS/browser picker.
2. Client captures one screenshot.
3. Screenshot is sent to /api/v1/screen/analyze.
4. Server forwards image and question to a configured OpenAI-compatible vision model.
5. Screenshot is not stored by API.

## Desktop security boundary
- Electron renderer uses contextIsolation=true, nodeIntegration=false, sandbox=true.
- Preload exposes only token read/write/delete and floating-window toggle.
- Token bytes are encrypted using Electron safeStorage before writing to app user-data directory.
- Audio and screen capture are initiated by visible user actions; no background capture loop is implemented.

## Known architectural gaps
- Root FastAPI application remains a single entry module and should be split into routers/services.
- Alembic is configured with initial schema and document-chunk revisions; future schema changes need explicit revisions and production PostgreSQL validation.
- Semantic embeddings are stored as JSON vectors in ordinary SQL rows for the beta; pgvector is a future scale/performance improvement.
- No Redis, distributed task queue or distributed rate limiter.
- Lexical retrieval is not vector RAG; no embedding provider or pgvector index.
- Desktop installer is not yet signed or auto-updated.
- Streaming AI endpoint is not yet consumed by web or desktop UI.
- Email verification, password reset, refresh-token rotation and complete admin/billing modules are not implemented.
