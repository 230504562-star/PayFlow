# ADR 0002 — Strategy Pattern for Card Networks

**Status:** Accepted  **Date:** 2026-12-13

## Context
Visa, Mastercard and Amex differ in card-number prefixes, valid lengths, CVV length
(3 vs 4), fees and limits. Writing `if brand == "VISA" ... elif ...` inside the payment
service would grow with every new network and break the Open/Closed Principle.

## Decision
Define an abstract `CardNetworkStrategy` with `matches`, `has_valid_length`,
`cvv_length`, `calculate_fee` and `authorize`. Each network is one subclass
(`VisaStrategy`, `MastercardStrategy`, `AmexStrategy`). A `CardNetworkResolver`
selects the right strategy from the card number. `PaymentService` only uses the
abstract type.

## Alternatives considered
* **if/elif chains in the service** — simple at first, unmaintainable later.
* **Configuration table (dict of rules)** — fine for data, but cannot hold behaviour
  such as a custom issuer call.

## Consequences
* (+) Adding a network (e.g. Troy) = one new class + register it; service unchanged
  (proved by a unit test).
* (+) Each network's rules are tested in isolation.
* (−) One more level of indirection.
