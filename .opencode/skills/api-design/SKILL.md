---
name: api-design
description: Use when designing or reviewing REST endpoints, HTTP status codes, request validation, response schemas, pagination, error responses, or API consistency in the FashionFlow AI backend.
---

# API Design

Goal: predictable, consistent, tenant-safe HTTP API.

## REST Conventions

- Use plural nouns and versioned prefixes (e.g. `/api/v1/products`, `/api/v1/conversations`).
- Paths must start with `/`; path parameter names must exactly match the function parameter names.
- Use GET for reads, POST for creation, PATCH/PUT for updates, DELETE for removal; keep operations idempotent where expected.
- Register routers explicitly in `backend/app/main.py` with `app.include_router(...)`.

## Status Codes

- 200 OK for successful reads/updates, 201 Created for new resources, 204 No Content for empty delete responses.
- 400 Bad Request for malformed input/validation, 401 Unauthorized for missing/invalid auth, 403 Forbidden for insufficient role.
- 404 Not Found for missing resources or resources belonging to another tenant (avoid leaking existence); never return 403 for another tenant's resource — 403 is reserved for insufficient role.
- 409 Conflict for uniqueness/state conflicts, 429 Too Many Requests for rate limits.
- Never return 400 for "not found".

## Validation and Schemas

- Validate all input through Pydantic v2 schemas; derive `id_tenant` from `current_user`, not from input.
- Return typed response schemas, not raw ORM objects, to avoid leaking `password_hash`, `access_token`, or internal columns.
- Keep request and response schemas separate; make field names consistent across the whole API.

## Pagination and Filtering

- Use `limit` and `offset` (or cursor) with explicit defaults and maximum bounds for all list endpoints.
- Always combine user filters with the mandatory `id_tenant` filter.
- Return consistent list envelopes (e.g. `items`, `total`, `limit`, `offset`).

## Error Responses

- Use `{"detail": "Error message"}` as the default error response shape across endpoints; do not introduce a custom error framework.
- Never expose stack traces, SQL statements, or secret values in error messages.

## Verification

Check OpenAPI docs (`/docs`) and TestClient responses for status codes, schema shape, and tenant isolation before reporting an endpoint complete.
