---
name: frontend-design
description: Use when building React components, styling, responsive layouts, accessibility, loading/error states, or API integration in the FashionFlow AI frontend.
---

# Frontend Design

Current frontend: Create React App in `react-fastapi/` (`App.js`, React, plain CSS). Planned target: Next.js + React + Tailwind CSS + TypeScript.

Do not introduce a new frontend stack (Next.js, Tailwind, TypeScript, new libraries) without explicit approval.

## Working With the Current Stack

- Follow the existing CRA file layout and conventions until a migration is approved.
- Keep components small and focused; extract a component only when it is reused or clearly separable.
- Use explicit props and `useState`/`useEffect` where needed; avoid unnecessary global state or abstraction layers.

## When Next.js / Tailwind / TypeScript Is Adopted

- Prefer the App Router and server components for data fetching where appropriate; keep client components for interactivity.
- Use TypeScript types derived from backend Pydantic response schemas to avoid drift.
- Use Tailwind utility classes consistently; avoid mixing ad-hoc CSS systems.

## UI Requirements

- Responsive by default (mobile-first, since store owners often use phones).
- Accessible: semantic HTML, labels for inputs, keyboard navigation, visible focus states, meaningful alt text.
- Every data view must handle loading, empty, and error states explicitly; never leave a blank screen on API failure.
- Never expose or store secrets in frontend code; keep API base URL in environment variables.

## API Integration

- Call versioned backend endpoints with auth tokens sent via `Authorization: Bearer <token>`.
- Handle 401 (redirect to login / refresh) and 403 (permission message) centrally.
- Never trust client-side tenant selection for authorization; the backend enforces tenant scope.
- Display backend validation errors next to the relevant fields.

## Verification

Run the available frontend checks (`npm test`, `npm run build`) before reporting completion; state clearly if any check could not be run. Do not install packages without approval.
