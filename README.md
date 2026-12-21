# PayFlow — Card Payment Processing System

**Course:** Software Design and Architecture (1413211013) — Atlas University
**Instructor:** Ali GÜNEŞ
**Team:** Hamza Awad (230504562), Bassem Abouhelal (250504534), Yoel Yerai (230504578)

PayFlow is a simplified card-payment backend. It supports **authorization, capture,
void, refund (full and partial) and transaction history**. The main goal is clean
design: a layered architecture, a rich domain model, design patterns (Strategy,
Repository, State), security awareness (tokenization, PCI DSS basics), and
architecture decisions documented as ADRs.

> Pure Python 3 standard library. **Nothing to install.** Works on macOS, Windows and Linux.

---

## 1. How to run in Visual Studio Code

1. Unzip the project and open the `PayFlow` folder in VS Code (**File → Open Folder…**).
2. Install the **Python** extension if VS Code asks (it is listed in the recommended extensions).
3. Open the terminal (**Terminal → New Terminal**) and run any of these:

| Command | What it does |
|---|---|
| `python3 main.py web` | **Web dashboard** — starts the server and opens it in your browser |
| `python3 main.py demo` | Automatic demo of every feature (best for the presentation) |
| `python3 main.py` | Interactive menu; data is saved in `data/transactions.json` |
| `python3 main.py api` | REST API on `http://127.0.0.1:8000` |
| `python3 -m unittest discover -s tests -t . -v` | Runs all 51 automated tests |

You can also press **F5** (or open **Run and Debug**) and pick one of the four
ready-made configurations: *Web dashboard, Interactive menu, Demo, REST API, Run all tests*.

On Windows, use `python` instead of `python3`. Python 3.9 or newer is required
(`python3 --version` to check; download from python.org if missing).

### Test cards (use any future expiry date)

| Network | Card number | CVV | Result |
|---|---|---|---|
| Visa | 4111 1111 1111 1111 | 123 | Approved |
| Mastercard | 5555 5555 5555 4444 | 123 | Approved |
| Amex | 3782 822463 10005 | 1234 | Approved |
| Visa | 4000 0000 0000 0002 | 123 | Declined by issuer |
| Visa | 4000 0000 0000 9995 | 123 | Insufficient funds |
| Mastercard | 5105 1051 0510 5100 | 123 | Card reported lost |

Amounts above 10,000.00 (20,000.00 for Amex) are declined (simulated card limit).

### Trying the API
Start it with `python3 main.py api`, then open `api-requests.http` in VS Code (with the
*REST Client* extension) and click **Send Request**, or use curl:

```bash
curl -X POST http://127.0.0.1:8000/payments/authorize \
  -H "Content-Type: application/json" \
  -d '{"card_number":"4111111111111111","exp_month":12,"exp_year":2030,"cvv":"123","amount":"100.00","currency":"USD","merchant_id":"shop1"}'
```

---

## 2. Features

* **Authorize** – validates the card (Luhn check, length, network, expiry, CVV), asks the
  simulated issuer, calculates the network fee, and saves the transaction (approved or declined).
* **Capture** – settles an authorized payment.
* **Void** – cancels an authorized payment *before* capture.
* **Refund** – full or partial, any number of times, never above the captured amount.
* **History** – list all transactions, or filter by card token, status or merchant.
* **Audit trail** – every transaction keeps a list of events (AUTHORIZE, CAPTURE, REFUND…).
* **Multi-currency** – USD, EUR, TRY (amounts stored in minor units — no float errors).
* **Two interfaces** (CLI + REST API) and **two storages** (memory + JSON file) using the same core.

## 3. Architecture (summary)

```
presentation/   CLI menu, REST API, demo         -> uses application
application/    PaymentService (use cases), card network strategies, repository interface
domain/         Transaction, Money, CardInfo, State classes, exceptions  (depends on nothing)
infrastructure/ InMemory + JSON repositories, mapper                      -> implements application ports
security/       Tokenization, Luhn, masking
bootstrap.py    Composition root: wires concrete classes together
```

| Pattern | Where | Why |
|---|---|---|
| **Strategy** | `application/card_networks.py` | Each card network has its own rules/fees; add a network without changing the service |
| **State** | `domain/states.py` | Legal operations depend on the transaction state; no if/else chains |
| **Repository** | `application/ports.py`, `infrastructure/repositories.py` | Business logic does not know how data is stored |
| **Value Object** | `domain/money.py`, `CardInfo` | Immutable, validated money and card data |
| **Factory method** | `Transaction.authorized()` / `.declined()`, `default_resolver()` | Objects are always created in a valid state |
| **Dependency Injection / Composition Root** | `bootstrap.py` | Swap storage, vault or clock (used by tests) |

Full details and UML diagrams: [`docs/architecture.md`](docs/architecture.md).
Decisions: [`docs/adr/`](docs/adr/). Progress report: [`docs/progress-report.md`](docs/progress-report.md).

## 4. Security (PCI DSS awareness)

* The full card number (PAN) is **never stored, logged, or returned** — only a token, brand, last 4 digits and expiry.
* The CVV is used only for validation and then discarded.
* Tokens are HMAC-SHA256 based: one-way, but the same card always gets the same token (used for history search).
* The API never logs request bodies and never exposes internal errors.
* Tests check that the saved JSON file never contains a card number or CVV.

> This is an educational project. A real payment system needs a certified vault/HSM,
> TLS, authentication, rate limiting and a real acquirer connection.

## 5. Project structure

```
PayFlow/
├── main.py                    # entry point (cli / demo / api)
├── api-requests.http          # ready API calls for VS Code
├── payflow/
│   ├── bootstrap.py
│   ├── domain/                # exceptions.py, money.py, states.py, transaction.py
│   ├── application/           # payment_service.py, card_networks.py, ports.py
│   ├── infrastructure/        # repositories.py, mapper.py
│   ├── security/              # tokenization.py
│   └── presentation/          # cli.py, api.py, demo.py, static/index.html (web dashboard)
├── tests/                     # 51 unit + integration tests
├── docs/
│   ├── architecture.md        # layers, class, state and sequence diagrams
│   ├── progress-report.md
│   └── adr/                   # 6 Architecture Decision Records
└── .vscode/                   # run configurations and test settings
```
