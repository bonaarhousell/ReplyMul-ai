---
name: anti-ai-slop
description: Use when writing or reviewing any code to prevent overengineering, boilerplate, duplicate functions, dead code, excessive comments, fake implementations, and unnecessary files or dependencies in FashionFlow AI.
---

# Anti-AI-Slop

Purpose: keep the codebase small, honest, and readable. Every new line must earn its place.

## Rules

- Implement the smallest solution that satisfies the request. Do not add "just in case" layers, factories, registries, or base classes for one caller.
- Prefer explicit `if/elif` and plain functions over clever abstractions, metaprogramming, or nested ternaries.
- Do not create utility modules, helpers, config files, or abstractions until a second real use case exists.
- Do not generate generic boilerplate (empty docstrings, `pass` stubs, placeholder TODOs, fake implementations). If something is not implemented, say so explicitly.
- Do not duplicate business logic. Search the repository first (`grep`/`glob`) before adding a function that may already exist.
- Delete dead code you introduce; never leave unused imports, unused parameters, or unreachable branches.
- Do not add comments that restate the code. Comment only when explaining a non-obvious constraint or business rule, and keep it short.
- Do not introduce a dependency unless the existing stack cannot solve the problem cleanly. Check `requirements.txt` and `react-fastapi/package.json` first.
- Do not create a new file when an existing file already owns that responsibility.

## Decision Checklist

Before writing code, answer:

1. Which existing file/class/function already handles part of this?
2. What is the minimal change to that existing code?
3. Can this be expressed with the standard library or an already-installed package?
4. What concrete failure will the new code handle? If none, do not add speculative error handling.
5. How will this be verified (test, command, or inspection)?

## Architectural Decisions

- Base decisions on evidence from the current code, not on assumed or planned architecture or unverified audit findings.
- When a requested design adds complexity, state the simpler alternative and why it is preferable before implementing.
