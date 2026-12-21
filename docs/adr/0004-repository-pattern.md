# ADR 0004 — Repository Pattern for Persistence

**Status:** Accepted  **Date:** 2026-12-13

## Context
Transactions must be stored and searched. We want fast tests without files, a simple
persistent storage for the demo, and the option to move to a real database later
(PostgreSQL) without touching business logic.

## Decision
The application layer owns an abstract `TransactionRepository`
(`save`, `get`, `list_all`, `find`). Infrastructure provides
`InMemoryTransactionRepository` (tests, demo) and `JsonFileTransactionRepository`
(interactive menu and API). JSON writes are atomic (temp file + rename).
A `mapper` converts entities to/from dictionaries.

## Alternatives considered
* **Calling a database directly from the service** — couples logic to storage.
* **SQLite now** — realistic, but JSON keeps the project dependency-free and the data
  easy to inspect for the presentation. A `SqliteTransactionRepository` can be added later.

## Consequences
* (+) Service is unaware of storage; both repositories pass the same contract tests.
* (+) In-memory repository returns copies, so unsaved changes never leak (tested).
* (−) The JSON file is not suitable for concurrent multi-process use; acceptable for this scope.
