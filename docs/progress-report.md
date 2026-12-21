# Progress Report — PayFlow

**Course:** Software Design and Architecture (1413211013)
**Instructor:** Ali GÜNEŞ
**Date:** 13 December 2026

**Group Members:**
- Hamza Awad — 230504562
- Bassem Abouhelal — 250504534
- Yoel Yerai — 230504578

## Project Name / Topic
**PayFlow — A Card Payment Processing System.** The project applies software design
principles and architectural patterns to build a simplified card payment backend that
handles authorization, capture, refund, void, and transaction history. The focus is on
clean domain modeling, design patterns (Strategy, Repository, State), layered
architecture, security awareness (tokenization, PCI DSS basics), and documenting
architectural decisions with ADRs.

## Objectives
1. Model the payment domain cleanly (Transaction, Money, CardInfo, lifecycle states).
2. Apply the Strategy, State and Repository patterns where they solve a real problem.
3. Build a layered architecture with clear dependency rules and SOLID principles.
4. Protect card data: tokenization, no PAN/CVV storage, safe logging.
5. Document every important design decision as an ADR.
6. Prove correctness with automated tests.

## Work Completed So Far
| Area | Status | Details |
|---|---|---|
| Requirements & use cases | Done | Authorize, capture, void, refund (full/partial), history |
| Domain model | Done | `Transaction`, `Money` (minor units), `CardInfo`, `TransactionEvent` |
| State pattern | Done | 6 states; illegal transitions rejected |
| Strategy pattern | Done | Visa, Mastercard, Amex strategies + resolver |
| Repository pattern | Done | Interface + in-memory and JSON-file implementations |
| Security | Done | Luhn validation, HMAC tokenization, masking, no PAN/CVV stored |
| Application service | Done | `PaymentService` with all use cases |
| Interfaces | Done | Web dashboard, interactive CLI, REST API, scripted demo |
| Tests | Done | 51 automated tests (unit, contract, API integration, security) |
| Documentation | Done | README, architecture document with UML diagrams, 6 ADRs |

## Architecture Summary
Layers: Presentation (CLI, REST API) → Application (PaymentService, strategies,
repository interface) → Domain (entities, value objects, states). Infrastructure
implements the repository interface; Security provides tokenization. All wiring is in
one composition root. See `docs/architecture.md` for class, state and sequence diagrams.

## Architectural Decisions (ADRs)
1. ADR-0001 Layered architecture
2. ADR-0002 Strategy pattern for card networks
3. ADR-0003 State pattern for the transaction lifecycle
4. ADR-0004 Repository pattern for persistence
5. ADR-0005 Tokenization and PCI DSS basics
6. ADR-0006 Money as integer minor units

## Task Distribution
| Member | Responsibilities |
|---|---|
| Hamza Awad | Domain model, State pattern, PaymentService, architecture document |
| Bassem Abouhelal | Strategy pattern (card networks), security/tokenization, ADRs 0002 & 0005 |
| Yoel Yerai | Repositories, REST API and CLI, tests, ADRs 0004 & 0006 |

## Challenges and Solutions
- **Floating-point errors in money** → store amounts as integer minor units (ADR-0006).
- **Complex lifecycle rules** (void vs refund) → State pattern makes illegal moves impossible (ADR-0003).
- **Storing card data safely** while still showing history per card → HMAC-based tokens (ADR-0005).
- **Testing time-dependent rules** (card expiry) → inject a clock into the service.

## Next Steps
- Add a SQLite repository to show the Repository pattern with a real database.
- Add idempotency keys so a repeated authorize request is not charged twice.
- Add an Observer/event publisher for notifications (e.g. email receipt after capture).
- Prepare the final presentation and live demo (`python3 main.py demo`).
