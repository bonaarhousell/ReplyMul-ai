# FashionFlow AI — Engineering Rules

## Project Understanding

FashionFlow AI is a multi-tenant AI Customer Service SaaS that initially targets fashion and apparel businesses.

- Backend: FastAPI, Python, PostgreSQL, SQLAlchemy, Pydantic, Alembic, JWT.
- Current frontend: Create React App (`react-fastapi/`). Planned target: Next.js + React + Tailwind CSS.
- Initial communication channel: WhatsApp. Future channels: Instagram DM, Shopee Chat.
- Multi-tenant from day one: every tenant's data is isolated by `id_tenant`.

Always inspect existing implementations before proposing changes. Never assume planned architecture is already implemented. Do not treat previous AI-generated audit findings as verified facts; inspect the actual source code before relying on any finding.

## Development Philosophy

- Understand before implementing.
- Explain the reasoning before making significant changes.
- Prefer simple and maintainable solutions.
- Avoid unnecessary abstractions.
- Avoid premature optimization.
- Avoid unnecessary dependencies.
- Avoid duplicated business logic.
- Make small, focused changes.
- Do not implement features outside the requested scope.
- Prefer readable code over clever code; prefer explicit `if/elif` over nested ternaries.

## Safety Rules

- Never delete files without explicit approval.
- Never modify `.env` without approval.
- Never execute destructive database operations.
- Never execute migrations without approval.
- Never modify existing database schemas without presenting the migration plan.
- Never overwrite existing user changes.
- Never perform `git reset`, `git clean`, or destructive git operations.
- Never commit or expose credentials.
- Never modify unrelated files.
- Never install dependencies without approval.

## Development Workflow

For every substantial task:

1. Inspect relevant existing files.
2. Understand the current architecture.
3. Identify dependencies and affected components.
4. Explain the proposed implementation.
5. Identify potential risks.
6. Wait for approval if the change is architectural, destructive, or security-sensitive.
7. Implement incrementally.
8. Run relevant tests.
9. Review the final diff.
10. Report what changed and what remains unverified.

## Tenant Isolation Requirement

Tenant isolation is a critical security requirement, not an optional feature.

- Derive `id_tenant` from the authenticated user, never from client-supplied input.
- Every tenant-scoped query must filter by `id_tenant`.
- Every tenant-owned table must store `id_tenant` or enforce it through a composite foreign key.
- Do not expose another tenant's private data through any endpoint, background job, or query.

## Verification Standard

- Never claim functionality works without appropriate verification.
- Backend tests: Pytest + FastAPI TestClient (to be established).
- Include tenant isolation and authentication tests for any new endpoint or query.
- Run available lint/typecheck/test commands before reporting completion; if unavailable, state clearly what was not verified.
