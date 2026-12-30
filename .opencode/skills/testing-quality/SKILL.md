---
name: testing-quality
description: Use when writing or running Pytest tests, FastAPI TestClient integration tests, unit tests, regression tests, authentication tests, or tenant isolation tests in FashionFlow AI.
---

# Testing Quality

Never claim functionality works without appropriate verification.

## Principles

- Backend testing approach: Pytest + FastAPI TestClient (to be established in this repository).
- Use a dedicated test database (`.env` defines `DB_TEST_NAME`); never run tests against the development/production database.
- Tests must be deterministic, independent, and clean up or roll back their own data.
- Test real behavior through dependencies and queries, not mocked-away business logic.

## Required Coverage

- **Tenant isolation:** create data for two tenants and assert each can only read/modify its own; assert another tenant's resource returns 404 (never 403).
- **Authentication:** missing token, invalid signature, expired token, inactive user, wrong role.
- **Authorization:** role-based access on protected endpoints.
- **Database integrity:** unique constraints, composite foreign keys, nullability, defaults, migration/model parity.
- **Unit tests:** pure business logic, token encryption/decryption, validation rules.
- **Integration tests:** endpoint + database + auth dependencies via TestClient.
- **Regression tests:** one test per fixed bug, named for the failure it prevents.
- **Webhooks (when added):** signature verification, idempotency, replay handling.

## Structure

- Keep tests under `backend/tests/`, mirrored by module (`test_products.py`, `test_auth.py`, ...).
- Use fixtures for `db_session`, `client`, `tenant_a`, `tenant_b`, `user_a`, `user_b`, and auth headers.
- Name tests by behavior: `test_product_endpoint_blocks_cross_tenant_access`.

## Running and Reporting

- Run the available test, lint, and typecheck commands before reporting completion.
- If no test suite or required dependency exists, state clearly what was not verified instead of claiming success.
- Do not install test dependencies without approval.
