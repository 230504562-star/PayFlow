# ADR 0003 — State Pattern for the Transaction Lifecycle

**Status:** Accepted  **Date:** 2026-12-13

## Context
Which operations are allowed depends on the transaction status: void is only allowed
before capture, refund only after capture, nothing after a decline, etc. Mistakes here
mean real money is lost (e.g. refunding a payment that was never captured).

## Decision
Model each status as a class derived from `TransactionState`
(Authorized, Captured, PartiallyRefunded, Declined, Voided, Refunded). The base class
forbids every operation; each state overrides only the operations it allows.
`Transaction` delegates `capture/void/refund` to its current state. Every transition
appends a `TransactionEvent` (audit trail).

## Alternatives considered
* **Status enum + if/else in each method** — rules spread across methods, easy to miss a case.
* **Transition table** — compact, but refund logic (partial vs full) needs behaviour.

## Consequences
* (+) Illegal transitions are impossible by design and raise `InvalidTransitionError`.
* (+) Lifecycle is easy to read and matches the state diagram 1-to-1.
* (−) Status must be mapped back to a state object when loading from storage (`state_for`).
