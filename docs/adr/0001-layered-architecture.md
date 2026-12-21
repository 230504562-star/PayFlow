# ADR 0001 — Use a Layered Architecture

**Status:** Accepted  **Date:** 2026-12-13

## Context
PayFlow must be easy to understand, test and extend. Payment logic is critical and must
not be mixed with user-interface code or storage details. We also want two interfaces
(CLI and REST API) on top of the same logic.

## Decision
Split the system into layers: **Presentation → Application → Domain**, with
**Infrastructure** and **Security** providing implementations. Dependencies point inward
only; the Domain layer imports nothing from other layers. Concrete classes are wired
in one composition root (`payflow/bootstrap.py`).

## Alternatives considered
* **Single module / "script" style** — fastest to write, but untestable and hard to change.
* **Microservices** — too heavy for a course project; adds network and deployment complexity.
* **Hexagonal (Ports & Adapters)** — very close to our choice; we borrowed the "port"
  idea for the repository interface but kept layer names familiar.

## Consequences
* (+) CLI and API reuse 100% of the business logic.
* (+) Each layer can be tested on its own.
* (−) More files and some boilerplate than a single script.
