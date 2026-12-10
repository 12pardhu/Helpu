# HELPU Phase 9 — Product Features

## Delivered scope

- Persisted theme and language preferences with server-side validation for dark/light/system and English/Telugu/Spanish.
- Read-only session sharing through random, hashed bearer tokens with expiry and owner-controlled revocation.
- Team foundations: create a workspace, owner membership, role-scoped invites, email-bound acceptance and member listing.
- Usage summary for the current month, including request and token totals.
- Billing overview contract that exposes current plan and explicitly reports checkout/payment processing as disabled until a provider and verified webhooks are configured.

## API additions

- `POST /api/v1/sessions/{id}/share`
- `GET /api/v1/shared/{token}` (public, read-only, expiring)
- `DELETE /api/v1/sessions/{id}/share/{share_id}`
- `POST /api/v1/teams`, `GET /api/v1/teams`
- `POST /api/v1/teams/{team_id}/invites`
- `POST /api/v1/teams/invites/accept`
- `GET /api/v1/usage/summary`
- `GET /api/v1/billing/overview`

## Security and limitations

- Share and invite tokens are returned once and stored only as SHA-256 hashes.
- Share links are read-only, expire after a bounded interval, and can be revoked by their owner.
- Team invite acceptance is restricted to the invited account email and each invite can be accepted once.
- Team membership is a foundation only; shared document/session permissions and organization-wide AI access are not enabled.
- Usage is reported, not quota-enforced. Payment checkout, payment methods, invoices and webhooks remain disabled. No real charge can be made from HELPU.

## Database

Migration `0004_phase9_product_features` adds session shares, teams, team members and team invites.
