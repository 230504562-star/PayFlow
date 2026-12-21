# PayFlow — Architecture Document

> Diagrams are written in Mermaid. They render on GitHub, and in VS Code with the
> "Markdown Preview Mermaid Support" extension (open this file → `Cmd+Shift+V`).

## 1. Goals and quality attributes

| Quality attribute | How PayFlow addresses it |
|---|---|
| **Correctness** | Money in integer minor units; lifecycle rules enforced by the State pattern; 51 tests |
| **Security** | Tokenization, PAN/CVV never stored or logged, safe error messages |
| **Maintainability** | Layered architecture, single responsibility per module, ADRs |
| **Extensibility** | New card network = new Strategy class; new storage = new Repository class |
| **Testability** | Dependencies injected (repository, vault, clock); in-memory repository for tests |

## 2. Layered architecture

```mermaid
flowchart TB
    subgraph Presentation
        CLI[CLI menu]
        API[REST API]
        DEMO[Demo script]
    end
    subgraph Application
        SVC[PaymentService]
        STRAT[CardNetworkStrategy + Resolver]
        PORT[[TransactionRepository interface]]
    end
    subgraph Domain
        TX[Transaction]
        ST[TransactionState classes]
        MONEY[Money]
        CARD[CardInfo]
    end
    subgraph Infrastructure
        MEM[InMemoryTransactionRepository]
        JSON[JsonFileTransactionRepository]
    end
    subgraph Security
        VAULT[TokenVault / Luhn / masking]
    end
    CLI --> SVC
    API --> SVC
    DEMO --> SVC
    SVC --> STRAT
    SVC --> PORT
    SVC --> VAULT
    SVC --> TX
    TX --> ST
    TX --> MONEY
    TX --> CARD
    MEM -. implements .-> PORT
    JSON -. implements .-> PORT
```

**Dependency rule:** arrows only point inward. The domain layer imports nothing from other
layers. Infrastructure *implements* an interface owned by the application layer
(Dependency Inversion). `bootstrap.py` is the only place that knows the concrete classes.

## 3. Class diagram

```mermaid
classDiagram
    class PaymentService {
        -TransactionRepository repo
        -TokenVault vault
        -CardNetworkResolver resolver
        -clock
        +authorize(AuthorizeRequest) Transaction
        +capture(id) Transaction
        +void(id) Transaction
        +refund(id, amount) Transaction
        +get(id) Transaction
        +history(card_token, status, merchant_id) List
    }
    class Transaction {
        +id
        +CardInfo card
        +Money amount
        +Money fee
        +Money refunded_amount
        +merchant_id
        +events: List~TransactionEvent~
        -TransactionState _state
        +capture()
        +void()
        +refund(Money)
        +status
        +refundable_amount
    }
    class TransactionState {
        <<abstract>>
        +capture(tx)
        +void(tx)
        +refund(tx, amount)
    }
    class AuthorizedState
    class CapturedState
    class PartiallyRefundedState
    class DeclinedState
    class VoidedState
    class RefundedState
    class Money {
        <<value object>>
        +amount_minor: int
        +currency
        +of(amount, currency)$
    }
    class CardInfo {
        <<value object>>
        +token
        +brand
        +last4
        +exp_month
        +exp_year
    }
    class CardNetworkStrategy {
        <<abstract>>
        +matches(pan) bool
        +has_valid_length(pan) bool
        +calculate_fee(Money) Money
        +authorize(pan, Money) AuthorizationResult
    }
    class VisaStrategy
    class MastercardStrategy
    class AmexStrategy
    class CardNetworkResolver {
        +resolve(pan) CardNetworkStrategy
    }
    class TransactionRepository {
        <<interface>>
        +save(tx)
        +get(id)
        +list_all()
        +find(...)
    }
    class InMemoryTransactionRepository
    class JsonFileTransactionRepository
    class TokenVault {
        +tokenize(pan) str
    }

    PaymentService --> TransactionRepository
    PaymentService --> CardNetworkResolver
    PaymentService --> TokenVault
    PaymentService ..> Transaction
    CardNetworkResolver o-- CardNetworkStrategy
    CardNetworkStrategy <|-- VisaStrategy
    CardNetworkStrategy <|-- MastercardStrategy
    CardNetworkStrategy <|-- AmexStrategy
    Transaction *-- CardInfo
    Transaction *-- Money
    Transaction --> TransactionState
    TransactionState <|-- AuthorizedState
    TransactionState <|-- CapturedState
    CapturedState <|-- PartiallyRefundedState
    TransactionState <|-- DeclinedState
    TransactionState <|-- VoidedState
    TransactionState <|-- RefundedState
    TransactionRepository <|.. InMemoryTransactionRepository
    TransactionRepository <|.. JsonFileTransactionRepository
```

## 4. Transaction lifecycle (state diagram)

```mermaid
stateDiagram-v2
    [*] --> AUTHORIZED: issuer approves
    [*] --> DECLINED: issuer rejects
    AUTHORIZED --> CAPTURED: capture
    AUTHORIZED --> VOIDED: void
    CAPTURED --> PARTIALLY_REFUNDED: refund (part)
    CAPTURED --> REFUNDED: refund (full)
    PARTIALLY_REFUNDED --> PARTIALLY_REFUNDED: refund (part)
    PARTIALLY_REFUNDED --> REFUNDED: refund (rest)
    DECLINED --> [*]
    VOIDED --> [*]
    REFUNDED --> [*]
```

Any other operation (e.g. void after capture, refund before capture, capture after void)
raises `InvalidTransitionError` (HTTP 409 in the API).

## 5. Sequence diagram — Authorize

```mermaid
sequenceDiagram
    actor Client
    participant API as REST API / CLI
    participant S as PaymentService
    participant R as CardNetworkResolver
    participant N as CardNetworkStrategy
    participant V as TokenVault
    participant Repo as TransactionRepository

    Client->>API: POST /payments/authorize
    API->>S: authorize(request)
    S->>S: normalize + Luhn check
    S->>R: resolve(pan)
    R-->>S: VisaStrategy
    S->>N: has_valid_length / CVV length
    S->>S: validate expiry, amount, currency
    S->>V: tokenize(pan)
    V-->>S: tok_xxx
    S->>N: authorize(pan, amount)
    N-->>S: approved / declined + reason
    S->>S: Transaction.authorized() or .declined()
    Note over S: PAN and CVV are discarded here
    S->>Repo: save(tx)
    S-->>API: Transaction
    API-->>Client: 201 Created (or 402 if declined)
```

## 6. Sequence diagram — Refund

```mermaid
sequenceDiagram
    actor Client
    participant S as PaymentService
    participant Repo as TransactionRepository
    participant T as Transaction
    participant St as Current State

    Client->>S: refund(id, "30.00")
    S->>Repo: get(id)
    Repo-->>S: Transaction
    S->>T: refund(Money 30.00)
    T->>St: refund(tx, amount)
    alt state is CAPTURED / PARTIALLY_REFUNDED and amount <= refundable
        St->>T: refunded_amount += amount
        St->>T: change state (PARTIALLY_REFUNDED or REFUNDED) + add event
    else otherwise
        St-->>S: InvalidTransitionError / RefundLimitExceededError
    end
    S->>Repo: save(tx)
    S-->>Client: updated Transaction
```

## 7. SOLID principles in PayFlow

| Principle | Example |
|---|---|
| **S** – Single Responsibility | `Money` only does money math; `TokenVault` only tokenizes; `mapper.py` only converts to/from JSON |
| **O** – Open/Closed | New card network = new `CardNetworkStrategy` subclass (see `test_open_closed_new_network_without_changing_service`) |
| **L** – Liskov Substitution | Both repositories pass the same contract tests (`RepositoryContract` in `tests/test_repositories.py`) |
| **I** – Interface Segregation | `TransactionRepository` has only the 3–4 methods the service needs |
| **D** – Dependency Inversion | `PaymentService` depends on the abstract repository; concrete classes injected in `bootstrap.py` |

## 8. Error handling

| Exception | Meaning | API status |
|---|---|---|
| `ValidationError` / `UnsupportedCardError` | Bad input | 400 |
| `TransactionNotFoundError` | Unknown id | 404 |
| `InvalidTransitionError` | Operation not allowed in current state | 409 |
| `RefundLimitExceededError` | Refund larger than refundable amount | 409 |
| Declined by issuer | Saved as DECLINED | 402 |
| Any unexpected error | Generic message, details not leaked | 500 |

## 9. Testing strategy

* **Unit tests** — Money, Luhn/tokenization, strategies, every state transition.
* **Contract tests** — same tests for both repository implementations.
* **Integration tests** — the real HTTP API on a random free port.
* **Security tests** — saved file never contains PAN or CVV.
* A fixed clock is injected so expiry tests are deterministic.

Run: `python3 -m unittest discover -s tests -t . -v` → 51 tests, all passing.
