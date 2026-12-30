---
name: backend-engineering
description: Use when implementing or modifying FastAPI routes, dependency injection, Pydantic v2 schemas, SQLAlchemy 2.x queries, services, configuration, or error handling in the FashionFlow AI backend.
---

# Backend Engineering

Stack: Python, FastAPI, Pydantic v2, SQLAlchemy 2.x, PostgreSQL, Alembic, JWT.

## Structure and Responsibilities

- `backend/app/main.py`: application creation and router registration only.
- `backend/app/routers/`: HTTP routing, parameter parsing, status codes. No business logic or raw SQL.
- `backend/app/schemas/`: Pydantic request/response models. Keep `from_attributes=True` for ORM responses.
- `backend/app/models/`: SQLAlchemy ORM definitions only.
- `backend/app/services/`: business logic and external integrations.
- `backend/app/database/setup_db.py`: engine, `SessionLocal`, `Base`, and `get_db`.

## Dependency Injection

- Always obtain a DB session via `Depends(get_db)`, never by instantiating a model or `SessionLocal()` inside an endpoint.
- Always obtain the authenticated user via `Depends(get_current_user)`.
- Keep dependencies small and composable (e.g. `get_db`, `get_current_user`, role/tenant guards).
- Never inject a tenant id from request body, query, or path; derive it from the authenticated user.

## Pydantic v2

- Use separate schemas for create, update, and response; do not reuse a create schema as a response schema.
- Enforce input constraints with `Field(min_length=..., max_length=...)` and `EmailStr` where appropriate.
- Match response field names explicitly to ORM columns, or use aliases consistently; verify with a TestClient response.
- Do not accept `id_tenant` from clients.

## SQLAlchemy 2.x

- Prefer typed `Mapped[...]` / `mapped_column(...)` declarations consistent with existing models.
- Use `select()` style queries when writing new query code; keep existing style consistent within a file.
- Return ORM objects only from the service layer; serialize through Pydantic response schemas.
- Commit in one place per request/unit of work; roll back on exceptions.

## Error Handling

- Use `HTTPException` in routers for expected HTTP errors with `{"detail": "Error message"}` responses (e.g. `HTTPException(status_code=404, detail="...")`); use accurate status codes: 404 for missing resources or another tenant's resource, 409 for conflicts, 401 for auth failures, 403 for insufficient role. Do not introduce a custom error framework.
- Do not expose internal exception messages, credentials, or SQL errors to clients.
- Convert service/domain errors into HTTP responses at the router boundary.

## Configuration

- Read settings through a single configuration module (`pydantic-settings` is already installed) instead of scattering `os.getenv` calls.
- Never hardcode secrets, database URLs, or tokens. Never log secret values.
- Check that any imported package is declared in `requirements.txt`.

## Verification

After backend changes, run available checks (import check, pytest, lint) and report exactly what was and was not verified.
