# HELPU Phase 4 — Knowledge Collections

## Scope
Phase 4 adds private, reusable knowledge collections to the existing document and retrieval pipeline. It does not create a separate embedding store: uploaded files continue to use the existing document chunking, embedding, reindexing, and retrieval services.

## User capabilities
- Create, list, rename, and delete collections.
- Upload PDF, DOCX, TXT, and Markdown documents into a selected collection.
- Move existing documents between a collection and the unassigned library.
- View document counts for each collection.
- Select a collection (or unassigned documents) as the Copilot knowledge context.
- Use the selected collection in typed Copilot prompts and detected-question/live interview answers.

## API
- `GET /api/v1/collections`
- `POST /api/v1/collections` — `{ "name": "...", "description": "..." }`
- `PATCH /api/v1/collections/{collection_id}`
- `DELETE /api/v1/collections/{collection_id}`
- `POST /api/v1/documents` — multipart file plus optional `collection_id`
- `PATCH /api/v1/documents/{document_id}` — `{ "collection_id": 123 }` or null to unassign
- AI requests accept `collection_id` or `include_unassigned`; collection membership is resolved server-side for the authenticated account.

## Privacy and lifecycle
Every collection and document operation filters by the authenticated `user_id`. A collection ID belonging to another account returns 404, including when supplied as AI context or as an upload destination. Deleting a collection preserves its documents and returns them to the unassigned library. Deleting a document removes its existing chunks through the existing document deletion flow.

## Storage
Alembic revision `0005_knowledge_collections` creates the collection table and adds a nullable collection foreign key to documents. Existing documents remain unassigned after migration. Document chunks and embeddings remain in the established tables.

## Verification
The Phase 4 CI workflow covers backend compilation, Alembic migration, backend tests, Docker build, web build, desktop build, and Windows installer build. The collection API tests cover CRUD, duplicate names, document assignment/movement, deletion behavior, and cross-account isolation. A passing build is not a substitute for final live smoke testing after deployment.
