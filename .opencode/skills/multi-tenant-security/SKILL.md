---
name: multi-tenant-security
description: Use when working on authentication, JWT, RBAC, authorization dependencies, tenant isolation, cross-tenant query prevention, or encrypting external credentials in FashionFlow AI.
---

# Multi-Tenant Security

Tenant isolation is a critical security requirement, not an optional feature. A store must never read or modify another store's data.

## Tenant Isolation

- Derive `id_tenant` from the authenticated user (`current_user.id_tenant`), never from request body, query string, path, or JWT claims supplied by the client.
- Every tenant-scoped query must include a filter on `id_tenant`, including nested relations, joins, and background jobs.
- When fetching by primary key (e.g. `id_product`), combine the key filter with `id_tenant == current_user.id_tenant`.
- Enforce tenant boundaries in the database via `id_tenant` columns and composite foreign keys/unique constraints where possible.
- Check both directions of every relation: a child record must belong to the same tenant as its parent.

## Authentication

- Use standard JWT claims: `exp` (UTC) for expiry, `sub`/user identifier, `iat`; validate signature and algorithm on decode.
- Hash passwords with a vetted password hashing algorithm; never store or log plaintext passwords.
- Reject inactive users (`is_active == False`) and return HTTP 401 for missing/invalid credentials, 403 for insufficient permissions.
- Load the user from the database on every authenticated request so deactivated/deleted users lose access immediately.

## Authorization / RBAC

- Define explicit roles (e.g. OWNER, STAFF) and enforce them through reusable FastAPI dependencies.
- Deny by default: an endpoint without an explicit auth dependency must not expose tenant data.
- Never trust a client-supplied role or tenant id.

## External Credentials

- Encrypt stored third-party secrets (WhatsApp `access_token`, API keys) using `backend/app/services/encryption.py`; inspect the actual implementation and verify encryption/decryption before relying on it.
- Never return credentials in API responses, logs, or error traces.
- Verify inbound webhook signatures (e.g. `X-Hub-Signature-256`) before processing, and make webhook handlers idempotent.

## Secret Management

- Never commit `.env` or hardcode `SECRET_KEY`, `TOKEN_KEY`, or database passwords.
- Provide `.env.example` with empty placeholders; rotate any exposed secret.

## Verification

Every new endpoint or query requires tests proving: (1) valid tenant access works, (2) another tenant's data returns 404 (never 403) or is filtered out, (3) unauthenticated/inactive users are rejected. Never claim security works without these tests.
